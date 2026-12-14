"""
train_friday.py

Training script for the FRIDAY custom wake-word verifier model using openWakeWord.
Uses the embedding model to extract speech features and trains a custom classifier.

This approach trains a custom trigger word detector for "FRIDAY" by:
1. Extracting speech embeddings from positive (FRIDAY) samples
2. Extracting embeddings from negative (background) samples
3. Training a logistic regression classifier on these embeddings
4. Exporting as a joblib file for use in the wake-word system

Usage:
    python train_friday.py              # Run full training pipeline
    python train_friday.py --generate-negative  # Only generate negative samples
    python train_friday.py --generate-synthetic  # Generate synthetic noise samples
    python train_friday.py test         # Test the trained model
"""

import os
import sys
import argparse
import numpy as np
import wave
import pickle
from pathlib import Path

# Enable offline mode for openwakeword
os.environ['OWW_OFFLINE'] = '1'
os.environ['HF_HOME'] = '/dev/null'

# Add the project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Check if we can import openwakeword
try:
    from openwakeword.utils import AudioFeatures
    OWW_AVAILABLE = True
except ImportError as e:
    print(f"openWakeWord not fully available: {e}")
    OWW_AVAILABLE = False

# Try to import sklearn components
try:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import cross_val_score
    SKLEARN_AVAILABLE = True
except ImportError as e:
    print(f"sklearn not available: {e}")
    SKLEARN_AVAILABLE = False


def check_training_data(positive_dir: str, negative_dir: str, verbose: bool = True):
    """Verify training data exists and is valid."""
    pos_path = Path(positive_dir)
    neg_path = Path(negative_dir)

    if not pos_path.exists():
        if verbose:
            print(f"[FAILED] Positive training directory not found: {pos_path}")
        return False, pos_path, neg_path

    positive_files = [f for f in pos_path.glob("*.wav") if f.stat().st_size > 1000]
    if not positive_files:
        if verbose:
            print(f"[FAILED] No valid WAV files found in {pos_path}")
        return False, pos_path, neg_path

    if verbose:
        print(f"[OK] Found {len(positive_files)} positive samples in {pos_path}")
        for f in positive_files[:3]:
            try:
                with wave.open(str(f), 'r') as wf:
                    print(f"  {f.name}: {wf.getnchannels()}ch, {wf.getframerate()}Hz, {wf.getnframes()} frames")
            except Exception as e:
                print(f"  {f.name}: Error reading - {e}")

    neg_files = [f for f in (neg_path.glob("*.wav") if neg_path.exists() else [])
                 if f.stat().st_size > 1000]
    if verbose:
        print(f"[OK] Found {len(neg_files)} negative samples in {neg_path}")

    return True, pos_path, neg_path


def generate_synthetic_negative_samples(negative_dir: str, num_samples: int = 100, duration: float = 2.0):
    """Generate synthetic negative/background samples using ambient noise.

    This creates synthetic noise samples that don't contain the FRIDAY wake word,
    suitable for training the verifier model.
    """
    negative_path = Path(negative_dir)
    negative_path.mkdir(parents=True, exist_ok=True)

    existing = [f for f in negative_path.glob("*.wav") if f.stat().st_size > 1000]
    if len(existing) >= num_samples:
        print(f"Already have {len(existing)} negative samples, skipping generation.")
        return existing

    needed = num_samples - len(existing)
    print(f"Generating {needed} synthetic negative samples...")

    # Use simple sine wave + noise as negative samples
    sample_rate = 16000
    amplitude = 0.3

    for i in range(needed):
        # Create a mix of low-frequency noise
        t = np.linspace(0, duration, int(sample_rate * duration))

        # Generate various types of background noise that don't match "FRIDAY"
        noise_type = i % 5

        if noise_type == 0:
            # White noise
            audio = np.random.randn(len(t)) * amplitude
        elif noise_type == 1:
            # Pink noise (filtered white noise)
            fft_noise = np.random.randn(int(sample_rate * duration // 2))
            pink = np.fft.irfft(fft_noise)[:len(t)]
            audio = pink * amplitude * 0.5
        elif noise_type == 2:
            # Low-frequency hum
            audio = np.sin(2 * np.pi * 60 * t) * amplitude * 0.3
        elif noise_type == 3:
            # Brown noise (even lower frequencies)
            audio = np.random.randn(len(t)).cumsum() * 0.01 * amplitude
        else:
            # Mixed noise
            t2 = np.linspace(0, duration, int(sample_rate * duration))
            audio = (np.random.randn(len(t)) * 0.5 + np.sin(2 * np.pi * 100 * t2) * 0.3) * amplitude

        # Normalize to 16-bit
        audio = (audio / np.max(np.abs(audio)) * 32767 * 0.8).astype(np.int16)

        file_name = f"negative_{len(existing) + i + 1:02d}.wav"
        file_path = negative_path / file_name

        with wave.open(str(file_path), 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(audio.tobytes())

        if (i + 1) % 10 == 0:
            print(f"  Generated {i+1}/{needed} samples...")

    print(f"[OK] Generated {needed} synthetic negative samples.")
    return [f for f in negative_path.glob("*.wav") if f.stat().st_size > 1000]


def load_audio_clip(file_path: str) -> np.ndarray:
    """Load a WAV file and return as numpy array."""
    with wave.open(str(file_path), 'rb') as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        n_frames = wf.getnframes()

        audio_data = wf.readframes(n_frames)

        # Convert to int16
        audio = np.frombuffer(audio_data, dtype=np.int16)

        # Handle stereo by converting to mono
        if n_channels == 2:
            audio = audio.reshape(-1, 2).mean(axis=1).astype(np.int16)

        return audio


def extract_features(audio_clips: list, feature_extractor: AudioFeatures) -> np.ndarray:
    """Extract embeddings from audio clips."""
    print(f"  Extracting features from {len(audio_clips)} clips...")

    all_features = []

    for i, clip_path in enumerate(audio_clips):
        try:
            audio = load_audio_clip(str(clip_path))
            # Ensure audio is 16-bit int
            if audio.dtype != np.int16:
                audio = audio.astype(np.int16)

            # Get embeddings
            embeddings = feature_extractor._get_embeddings(audio)
            all_features.append(embeddings)

            if (i + 1) % 5 == 0:
                print(f"    Processed {i+1}/{len(audio_clips)} clips...")
        except Exception as e:
            print(f"    Error processing {clip_path}: {e}")
            continue

    if not all_features:
        return np.array([])

    # Stack and average features across clips
    return np.vstack(all_features)


def train_friday_model(positive_dir: str, negative_dir: str, output_path: str):
    """Train the custom FRIDAY verifier model.

    Uses the openWakeWord embedding model to extract speech features,
    then trains a logistic regression classifier to distinguish FRIDAY speech
    from background noise.
    """
    print(f"\n=== Training FRIDAY Custom Wake-Word Model ===\n")
    print(f"Positive samples: {positive_dir}")
    print(f"Negative samples: {negative_dir}")
    print(f"Output: {output_path}")

    # Create output directory if needed
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Get lists of files
    positive_files = sorted([f for f in Path(positive_dir).glob("*.wav") if f.stat().st_size > 1000])
    negative_files = sorted([f for f in Path(negative_dir).glob("*.wav") if f.stat().st_size > 1000])

    if len(positive_files) < 3:
        print(f"[FAILED] Need at least 3 positive samples, found {len(positive_files)}")
        return False

    if len(negative_files) < 10:
        print(f"[FAILED] Need at least 10 negative samples, found {len(negative_files)}")
        return False

    print(f"\nUsing {len(positive_files)} positive WAV files, {len(negative_files)} negative WAV files")

    try:
        # Initialize the feature extractor (uses embedding model)
        print("\nInitializing feature extractor...")
        feature_extractor = AudioFeatures(device='cpu')

        print(f"  Feature extractor initialized with embedding model")

        # Extract embeddings from positive samples (FRIDAY)
        print("\n--- Processing positive samples (FRIDAY) ---")
        positive_embeddings = extract_features(positive_files, feature_extractor)

        # Extract embeddings from negative samples (background)
        print("\n--- Processing negative samples (background) ---")
        negative_embeddings = extract_features(negative_files, feature_extractor)

        if len(positive_embeddings) == 0:
            print(f"\n[FAILED] No features extracted from positive samples!")
            print("  Make sure the audio files contain voice saying 'FRIDAY'")
            return False

        if len(negative_embeddings) == 0:
            print(f"\n[FAILED] No features extracted from negative samples!")
            return False

        print(f"\nFeature extraction complete:")
        print(f"  Positive samples: {len(positive_embeddings)} feature vectors")
        print(f"  Negative samples: {len(negative_embeddings)} feature vectors")
        print(f"  Feature dimension: {positive_embeddings.shape[1]}")

        # Create labels
        positive_labels = np.ones(len(positive_embeddings))
        negative_labels = np.zeros(len(negative_embeddings))

        # Combine features and labels
        X = np.vstack((positive_embeddings, negative_embeddings))
        y = np.concatenate((positive_labels, negative_labels))

        print(f"\nTraining logistic regression classifier...")
        print(f"  Training data: {len(X)} samples")

        # Flatten features: reshape from (n_samples, n_features) to (n_samples, flattened_features)
        # The embeddings are already 2D, but we need to flatten any extra dimensions
        if X.ndim > 2:
            X = X.reshape(X.shape[0], -1)

        print(f"  Feature shape after flattening: {X.shape}")

        # Train logistic regression model with balanced class weights
        clf = LogisticRegression(
            random_state=42,
            max_iter=1000,
            class_weight='balanced',
            C=0.1,
            solver='lbfgs'
        )

        # Create a simple pipeline with just the scaler and classifier
        # (no FunctionTransformer needed since we flatten manually above)
        pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('clf', clf)
        ])

        pipeline.fit(X, y)

        # Evaluate on training data
        train_score = pipeline.score(X, y)
        print(f"  Training accuracy: {train_score:.4f}")

        # Evaluate with cross-validation
        if SKLEARN_AVAILABLE and len(y) > 5:
            try:
                min_class_samples = min(sum(y), len(y)-sum(y))
                cv_folds = min(3, min_class_samples)
                if cv_folds >= 2:
                    cv_scores = cross_val_score(pipeline, X, y, cv=cv_folds)
                    print(f"  Cross-validation accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
            except Exception as e:
                print(f"  Cross-validation skipped: {e}")

        # Save the model
        print(f"\nSaving model to {output_path}...")
        with open(output_path, "wb") as f:
            pickle.dump(pipeline, f)

        # Verify the model was created
        if os.path.exists(output_path):
            size = os.path.getsize(output_path)
            print(f"[OK] Training complete! Model saved to {output_path}")
            print(f"  Model size: {size} bytes")
            return True
        else:
            print(f"[FAILED] Output file not found at {output_path}")
            return False

    except Exception as e:
        print(f"\n[FAILED] Training failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_model(model_path: str, sample_rate: int = 16000):
    """Test the trained verifier model with a sample audio clip."""
    print(f"\n=== Testing {model_path} ===\n")

    if not os.path.exists(model_path):
        print(f"[FAILED] Model not found at {model_path}")
        return False

    try:
        # Load model
        with open(model_path, "rb") as f:
            model = pickle.load(f)

        print("Model loaded successfully!")

        # Create feature extractor
        feature_extractor = AudioFeatures(device='cpu')

        # Test with a real FRIDAY sample if available
        test_dir = Path(os.path.dirname(model_path)) / "friday_awake"

        if test_dir.exists():
            test_files = sorted([f for f in test_dir.glob("*.wav") if f.stat().st_size > 1000])
            if test_files:
                print(f"\nTest with real 'FRIDAY' samples:")

                # Test with positive samples (should predict 1.0)
                for test_file in test_files[:3]:
                    with wave.open(str(test_file), 'rb') as wf:
                        audio_data = wf.readframes(wf.getnframes())
                        audio = np.frombuffer(audio_data, dtype=np.int16)

                    embeddings = feature_extractor._get_embeddings(audio)
                    # Average the embeddings across segments
                    if embeddings.ndim == 2:
                        avg_emb = embeddings.mean(axis=0).reshape(1, -1)
                    else:
                        avg_emb = embeddings.reshape(1, -1)

                    pred = model.predict_proba(avg_emb)[0]
                    print(f"  {test_file.name}: P(FRIDAY)={pred[1]:.4f}, P(noise)={pred[0]:.4f}")

        # Test with negative samples (should predict 0.0)
        neg_dir = Path(os.path.dirname(model_path)) / "negative"
        if neg_dir.exists():
            neg_files = sorted([f for f in neg_dir.glob("*.wav") if f.stat().st_size > 1000])
            if neg_files:
                print(f"\nTest with negative (noise) samples:")

                for test_file in neg_files[:3]:
                    with wave.open(str(test_file), 'rb') as wf:
                        audio_data = wf.readframes(wf.getnframes())
                        audio = np.frombuffer(audio_data, dtype=np.int16)

                    embeddings = feature_extractor._get_embeddings(audio)
                    if embeddings.ndim == 2:
                        avg_emb = embeddings.mean(axis=0).reshape(1, -1)
                    else:
                        avg_emb = embeddings.reshape(1, -1)

                    pred = model.predict_proba(avg_emb)[0]
                    print(f"  {test_file.name}: P(FRIDAY)={pred[1]:.4f}, P(noise)={pred[0]:.4f}")

        print("\n[OK] Test complete!")
        return True

    except Exception as e:
        print(f"[FAILED] Test error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main entry point for training."""
    import sys

    # Paths
    project_root = os.path.dirname(os.path.abspath(__file__))
    positive_dir = os.path.join(project_root, "training-data", "friday_awake")
    negative_dir = os.path.join(project_root, "training-data", "negative")
    output_path = os.path.join(project_root, "training-data", "friday_verifier.joblib")

    # Check if first positional arg is "test"
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_model(output_path)
        return

    parser = argparse.ArgumentParser(
        description="Train FRIDAY custom wake-word verifier model"
    )
    parser.add_argument(
        "--generate-synthetic",
        action="store_true",
        help="Generate synthetic negative samples (non-interactive)"
    )
    parser.add_argument(
        "--generate-negative",
        action="store_true",
        help="Record negative samples via microphone (interactive)",
    )

    args = parser.parse_args()

    print("=== FRIDAY Wake-Word Model Training ===\n")

    # Step 1: Check positive training data
    ok, pos_path, neg_path = check_training_data(positive_dir, negative_dir)
    if not ok:
        print("\nPlease run record_friday.py first to collect training samples.")
        print("Sample recordings should be in: training-data/friday_awake/")
        return False

    # Step 2: Generate negative samples
    if args.generate_synthetic:
        print("\n--- Generating synthetic negative samples ---")
        generate_synthetic_negative_samples(negative_dir, num_samples=100)
    elif args.generate_negative:
        print("\n--- Recording negative samples via microphone ---")
        print("(Not implemented - use synthetic noise generator or manual recordings)")
        print("Run with --generate-synthetic instead")
        return False
    else:
        print("\n--- Generating default negative samples ---")
        generate_synthetic_negative_samples(negative_dir, num_samples=100)

    # Step 3: Verify we have enough data
    neg_files = list(Path(negative_dir).glob("*.wav")) if Path(negative_dir).exists() else []
    if len(neg_files) < 20:
        print(f"Warning: Only {len(neg_files)} negative samples. Consider generating more.")

    # Step 4: Train the model
    success = train_friday_model(
        positive_dir=str(pos_path),
        negative_dir=str(neg_path),
        output_path=output_path
    )

    if success:
        print("\n=== Training Summary ===")
        print(f"Model saved to: {output_path}")
        print("\nTo use this model in Friday:")
        print(f"  python -c \"from friday.voice.wakeword import WakeWord; ww = WakeWord('{output_path}')\"")

    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)