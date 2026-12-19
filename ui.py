import os
import datetime
import subprocess
import time

def clear_terminal():
    os.system("cls" if os.name == "nt" else "clear")

def display_menu(balance):
    clear_terminal()
    
    header_left = "Personal Financial Manager"
    header_right = f"{balance:,}Ks"
    print(f"{header_left:<35}{header_right:>25}")
    
    now = f"{datetime.datetime.now():%d/%B/%Y %I:%M:%S %p}"
    print(f"{now:>60}\n")
    
    print("1. Expense")
    print("2. Income")
    print("3. Exit\n")

def get_user_input():
    while True:
        try:
            choice = int(input("Enter your choice (1-3): "))
            if 1 <= choice <= 3:
                return choice
            print("Invalid choice. Please enter a number between 1 and 3.")
            break

        except ValueError:
            print("Invalid input. Please enter a number.")
            break

            
