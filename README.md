# 💸 Splitwise Clone (Tkinter Version)

A simple **Splitwise-like desktop application** built using **Python (Tkinter GUI)**.  
This project helps groups of friends, roommates, or colleagues easily **split bills, track expenses, and calculate settlements**.

---

## 🚀 Features

- 📂 **Multi-group support**  
  - Create and manage multiple groups (e.g., Trips, Parties, Roommates).

- 👥 **Member management**  
  - Add new members with name & phone number.  
  - Add existing global members across groups.  
  - Delete members (if no expenses are linked).

- 🧾 **Expense tracking**  
  - Add expenses with payer, amount, description, and timestamp.  
  - Expenses are split equally among group members.  
  - Remove expenses if entered incorrectly.

- 📊 **Balance calculation**  
  - Automatically computes balances for each member.  
  - Shows **who owes whom** with suggested settlements (using a min-cash-flow algorithm).  
  - Positive balances (in green) → amount to receive.  
  - Negative balances (in red) → amount to pay.

- 💾 **File operations**  
  - Save and open groups as `.json` files.  
  - Supports **Save As** to create multiple versions.  

- 🎨 **User-friendly UI**  
  - Built using **Tkinter with ttk styling**.  
  - Intuitive layout with members, expenses, and balances displayed clearly.  

---

## 📷 Screenshots

*(Add screenshots here once you run the app, e.g., group selection screen, expenses table, settlements view)*

---

## 🛠️ Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/your-username/splitwise-tkinter.git
   cd splitwise-tkinter
