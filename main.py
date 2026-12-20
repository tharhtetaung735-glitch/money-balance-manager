import sys
import time
from ui import display_menu, get_user_input
from transactions import add_expense, add_income
from storage import load_balance, save_balance
from terminal import clear_terminal

def handle_choice(choice, balance):

    if choice == 1:
        balance = add_expense(balance)
        save_balance(balance)

    elif choice == 2:
        balance = add_income(balance)
        save_balance(balance)

    elif choice == 3:
        print("Exiting...")
        time.sleep(1)
        clear_terminal()
        sys.exit()
        
    return balance

def main():
    balance = load_balance()
    
    while True:
        display_menu(balance)
        choice = get_user_input()
        balance = handle_choice(choice, balance)
        time.sleep(1)

if __name__ == "__main__":
    main()
