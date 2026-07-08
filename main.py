from friday.core.friday import Friday

friday = Friday()

print("=" * 40)
print("      F.R.I.D.A.Y ONLINE")
print("=" * 40)

while True:

    prompt = input("\nSir: ")

    if prompt.lower() in ["exit", "quit"]:

        print("\nF.R.I.D.A.Y: Goodbye, Sir.")
        break

    answer = friday.ask(prompt)

    print("\nF.R.I.D.A.Y:", answer)