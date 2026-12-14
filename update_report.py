with open('Phase3_Final_Handover.md', 'r') as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if '| `moonshine` | **Not installed** |' in line:
        # Find the third pipe to keep the description
        parts = line.split('|')
        new_lines.append(f"| `moonshine` | ✅ Installed (v0.1.7) |{parts[3]}")
    elif '| Piper .onnx model file | **Not downloaded** |' in line:
        parts = line.split('|')
        new_lines.append(f"| Piper .onnx model file | **Not downloaded** |{parts[3]}")
    else:
        new_lines.append(line)

with open('Phase3_Final_Handover.md', 'w') as f:
    f.writelines(new_lines)
print('Done')