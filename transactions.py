import os

def clear_terminal():
    os.system("cls" if os.name == "nt" else "clear")

def get_amount(prompt_text):
    while True:
        try:
            amount = int(input(prompt_text))
            if amount > 0:
                return amount
            print("Amount must be greater than 0 Ks.")

        except ValueError:
            print("Invalid input. Please enter a valid number.")

def add_expense(balance):
    clear_terminal()

    print("\n--- Add Income ---")
    amount = get_amount("Enter income amount (Ks): ")
    balance = balance + amount
    print(f"Added +{amount:,}Ks! New balance: {balance:,}Ks")
    
    return balance

def add_income(balance):
    clear_terminal()

    print("\n--- Add Expense ---")
    amount = get_amount("Enter expense amount (Ks): ")
    
    if amount > balance:
        print(f"Not enough balance! You only have {balance:,}Ks.")
        return balance
        
    balance = balance - amount
    print(f"Spent -{amount:,}Ks! Remaining balance: {balance:,}Ks")
    return balance



