from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Optional, Tuple

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

TWOPLACES = Decimal('0.01')

def d(x) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(str(x))

def money(x: Decimal | float | int) -> str:
    return str(d(x).quantize(TWOPLACES, rounding=ROUND_HALF_UP))

def now_str() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M')

@dataclass
class Member:
    name: str
    phone: str

@dataclass
class Expense:
    payer_index: int
    amount: str
    description: str
    timestamp: str

@dataclass
class GroupData:
    group_name: str
    members: List[Member]
    expenses: List[Expense]

    def to_json(self) -> dict:
        return {
            'group_name': self.group_name,
            'members': [asdict(m) for m in self.members],
            'expenses': [asdict(e) for e in self.expenses],
        }

    @staticmethod
    def from_json(obj: dict) -> 'GroupData':
        members = [Member(**m) for m in obj.get('members', [])]
        expenses = [Expense(**e) for e in obj.get('expenses', [])]
        return GroupData(group_name=obj.get('group_name', 'My Group'), members=members, expenses=expenses)

@dataclass
class AppData:
    groups: List[GroupData]
    all_members: List[Member]

    def to_json(self):
        return {
            "groups": [g.to_json() for g in self.groups],
            "all_members": [asdict(m) for m in self.all_members]
        }

    @staticmethod
    def from_json(obj: dict) -> 'AppData':
        groups = [GroupData.from_json(g) for g in obj.get("groups", [])]
        all_members = [Member(**m) for m in obj.get("all_members", [])]
        return AppData(groups=groups, all_members=all_members)

def compute_balances(g: GroupData) -> Dict[int, Decimal]:
    n = len(g.members)
    bals: Dict[int, Decimal] = {i: d(0) for i in range(n)}
    if n == 0:
        return bals
    for exp in g.expenses:
        amt = d(exp.amount)
        share = (amt / d(n)).quantize(TWOPLACES)
        bals[exp.payer_index] += amt
        for i in range(n):
            bals[i] -= share
        remainder = amt - share * n
        if remainder != 0:
            bals[exp.payer_index] += remainder
    for k in list(bals.keys()):
        bals[k] = bals[k].quantize(TWOPLACES)
    return bals

def min_cash_flow(balances: Dict[int, Decimal]) -> List[Tuple[int, int, Decimal]]:
    debtors = [(idx, -amt) for idx, amt in balances.items() if amt < 0]
    creditors = [(idx, amt) for idx, amt in balances.items() if amt > 0]
    debtors.sort(key=lambda x: x[1], reverse=True)
    creditors.sort(key=lambda x: x, reverse=True)
    i = j = 0
    transfers = []
    while i < len(debtors) and j < len(creditors):
        di, d_amt = debtors[i]
        cj, c_amt = creditors[j]
        pay = min(d_amt, c_amt)
        transfers.append((di, cj, pay.quantize(TWOPLACES)))
        d_amt -= pay
        c_amt -= pay
        if d_amt == 0:
            i += 1
        else:
            debtors[i] = (di, d_amt)
        if c_amt == 0:
            j += 1
        else:
            creditors[j] = (cj, c_amt)
    return transfers

class SplitwiseTk:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.geometry('1000x700')
        self.root.minsize(1000, 700)
        self.root.option_add("*Font", "Arial 10")

        self.app_data = AppData(groups=[], all_members=[])
        self.group: Optional[GroupData] = None
        self.current_group_index: Optional[int] = None
        self.current_file: Optional[str] = None

        self._apply_styles()
        self._build_ui()
        self._refresh_all()

    def _apply_styles(self):
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass
        style.configure('TFrame', background="#F7F9FC")
        style.configure('TLabelFrame', background="#F7F9FC", font=("Arial", 10, "bold"))
        style.configure('TLabel', background="#F7F9FC", font=("Arial", 10))
        style.configure('TButton', font=("Arial", 10, "bold"), padding=6)
        style.map('TButton', background=[('active', '#DCEEFF')])
        style.configure("Treeview", font=("Arial", 10), rowheight=24)
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill=tk.X)
        grp_bar = ttk.Frame(top, padding=4)
        grp_bar.pack(fill=tk.X, pady=4)
        ttk.Label(grp_bar, text="Select Group:").pack(side=tk.LEFT)
        self.group_select = ttk.Combobox(grp_bar, state="readonly", width=30)
        self.group_select.bind("<<ComboboxSelected>>", lambda e: self.select_group())
        self.group_select.pack(side=tk.LEFT, padx=5)
        ttk.Button(grp_bar, text="Add Group", command=self.add_group).pack(side=tk.LEFT, padx=5)
        ttk.Button(grp_bar, text='Open', command=self.open_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(grp_bar, text='Save', command=self.save_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(grp_bar, text='Save As', command=self.save_file_as).pack(side=tk.LEFT, padx=2)

        paned = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        left = ttk.Frame(paned, padding=8)
        paned.add(left, weight=1)

        members_frame = ttk.LabelFrame(left, text='Members', padding=8)
        members_frame.pack(fill=tk.X, pady=4)
        row = ttk.Frame(members_frame)
        row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text='Name').grid(row=0, column=0, padx=4)
        ttk.Label(row, text='Phone').grid(row=0, column=1, padx=4)
        self.member_name = tk.StringVar()
        self.member_phone = tk.StringVar()
        ttk.Entry(row, textvariable=self.member_name, width=20).grid(row=1, column=0, padx=4)
        ttk.Entry(row, textvariable=self.member_phone, width=20).grid(row=1, column=1, padx=4)
        ttk.Button(row, text='Add Member', command=self.add_member).grid(row=1, column=2, padx=6)
        ttk.Button(row, text='Add Existing', command=self.add_existing_member_to_group).grid(row=1, column=3, padx=6)
        self.members_list = tk.Listbox(members_frame, height=6)
        self.members_list.pack(fill=tk.X, pady=6)

        exp_frame = ttk.LabelFrame(left, text='Add Expense (equal split)', padding=8)
        exp_frame.pack(fill=tk.X, pady=4)
        self.payer_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.desc_var = tk.StringVar()
        form = ttk.Frame(exp_frame)
        form.pack(fill=tk.X, pady=4)
        ttk.Label(form, text='Payer').grid(row=0, column=0, padx=4, pady=2, sticky='w')
        self.payer_combo = ttk.Combobox(form, textvariable=self.payer_var, state='readonly')
        self.payer_combo.grid(row=1, column=0, padx=4, pady=2, sticky='w')
        ttk.Label(form, text='Amount').grid(row=0, column=1, padx=4, pady=2)
        ttk.Entry(form, textvariable=self.amount_var, width=12).grid(row=1, column=1, padx=4, pady=2)
        ttk.Label(form, text='Description').grid(row=0, column=2, padx=4, pady=2)
        ttk.Entry(form, textvariable=self.desc_var, width=26).grid(row=1, column=2, padx=4, pady=2)
        ttk.Button(exp_frame, text='Add Expense', command=self.add_expense).pack(pady=6)

        right = ttk.Frame(paned, padding=8)
        paned.add(right, weight=2)

        exp_table_frame = ttk.LabelFrame(right, text='Expenses', padding=6)
        exp_table_frame.pack(fill=tk.BOTH, expand=True)
        cols = ('when', 'payer', 'amount', 'desc')
        self.exp_table = ttk.Treeview(exp_table_frame, columns=cols, show='headings', height=12)
        self.exp_table.tag_configure('oddrow', background='#F5F5F5')
        self.exp_table.tag_configure('evenrow', background='#FFFFFF')
        for c, w in zip(cols, (130, 160, 110, 300)):
            self.exp_table.heading(c, text=c.title())
            self.exp_table.column(c, width=w, anchor='w')
        self.exp_table.pack(fill=tk.BOTH, expand=True)

        bal_frame = ttk.LabelFrame(right, text='Balances & Suggested Settlements', padding=6)
        bal_frame.pack(fill=tk.BOTH, expand=False, pady=(8, 0))
        self.balances_table = ttk.Treeview(bal_frame, columns=('name', 'amount'), show='headings', height=6)
        self.balances_table.heading('name', text='Member')
        self.balances_table.heading('amount', text='Balance')
        self.balances_table.column('name', width=160)
        self.balances_table.column('amount', width=100, anchor='e')
        self.balances_table.tag_configure('positive', foreground='green')
        self.balances_table.tag_configure('negative', foreground='red')
        self.balances_table.pack(fill=tk.BOTH, expand=True)

        btns = ttk.Frame(bal_frame)
        btns.pack(fill=tk.X, pady=6)
        ttk.Button(btns, text='Recalculate', command=self._refresh_balances).pack(side=tk.LEFT, padx=6)
        ttk.Button(btns, text='Remove Selected Expense', command=self.remove_selected_expense).pack(side=tk.LEFT, padx=6)
        ttk.Button(btns, text='Delete Selected Member', command=self.delete_selected_member).pack(side=tk.LEFT, padx=6)

        self.status_var = tk.StringVar(value='Ready')
        status = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor='w')
        status.pack(fill=tk.X, side=tk.BOTTOM)

    # === Multi-group ===
    def add_group(self):
        name = simpledialog.askstring("New Group", "Enter group name:")
        if not name:
            return
        new_group = GroupData(group_name=name, members=[], expenses=[])
        self.app_data.groups.append(new_group)
        self.current_group_index = len(self.app_data.groups) - 1
        self.group = new_group
        self.refresh_groups_dropdown()
        self._refresh_all()

    def refresh_groups_dropdown(self):
        self.group_select['values'] = [g.group_name for g in self.app_data.groups]
        if self.current_group_index is not None:
            self.group_select.current(self.current_group_index)

    def select_group(self):
        idx = self.group_select.current()
        if idx < 0:
            return
        self.current_group_index = idx
        self.group = self.app_data.groups[idx]
        self._refresh_all()

    # === Member Actions ===
    def add_existing_member_to_group(self):
        if self.group is None:
            messagebox.showwarning("No Group", "Select a group first.")
            return
        if not self.app_data.all_members:
            messagebox.showinfo("No Members", "No global members available.")
            return

        popup = tk.Toplevel(self.root)
        popup.title("Select Global Members")
        popup.geometry("300x300")
        tk.Label(popup, text="Select Members to Add").pack(pady=5)

        listbox = tk.Listbox(popup, selectmode=tk.MULTIPLE)
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        for m in self.app_data.all_members:
            listbox.insert(tk.END, f"{m.name} — {m.phone}")

        def confirm_selection():
            selected_indices = listbox.curselection()
            for idx in selected_indices:
                member = self.app_data.all_members[idx]
                if member not in self.group.members:
                    self.group.members.append(member)
            self._refresh_members()
            popup.destroy()

        ttk.Button(popup, text="Add Selected", command=confirm_selection).pack(pady=5)
        popup.transient(self.root)
        popup.grab_set()
        self.root.wait_window(popup)

    def add_member(self):
        if self.group is None:
            messagebox.showwarning('No Group', 'Select a group first.')
            return
        name = self.member_name.get().strip()
        phone = self.member_phone.get().strip()
        if not name or not phone:
            messagebox.showwarning('Missing Info', 'Please enter both name and phone number.')
            return
        new_member = Member(name=name, phone=phone)
        self.group.members.append(new_member)
        if all(m.name != name or m.phone != phone for m in self.app_data.all_members):
            self.app_data.all_members.append(new_member)
        self.member_name.set('')
        self.member_phone.set('')
        self._refresh_members()
        self._set_status(f'Added member {name}')

    def delete_selected_member(self):
        if self.group is None:
            return
        sel = self.members_list.curselection()
        if not sel:
            messagebox.showinfo('Select Member', 'Choose a member to delete.')
            return
        idx = sel[0]
        name = self.group.members[idx].name
        if any(exp.payer_index == idx for exp in self.group.expenses):
            messagebox.showwarning('Cannot Delete', 'This member has recorded expenses.')
            return
        for exp in self.group.expenses:
            if exp.payer_index > idx:
                exp.payer_index -= 1
        del self.group.members[idx]
        self._refresh_all()

    # === Expenses ===
    def add_expense(self):
        if self.group is None or not self.group.members:
            messagebox.showwarning('No Members', 'Add members first.')
            return
        payer_name = self.payer_var.get()
        try:
            payer_index = [m.name for m in self.group.members].index(payer_name)
        except ValueError:
            messagebox.showwarning('Select Payer', 'Please select a payer.')
            return
        try:
            amt = d(self.amount_var.get())
            if amt <= 0:
                raise ValueError
        except Exception:
            messagebox.showwarning('Invalid Amount', 'Enter a positive number for amount.')
            return
        desc = self.desc_var.get().strip() or 'Expense'
        exp = Expense(payer_index=payer_index, amount=money(amt), description=desc, timestamp=now_str())
        self.group.expenses.append(exp)
        self.amount_var.set('')
        self.desc_var.set('')
        self._refresh_expenses()
        self._refresh_balances()

    def remove_selected_expense(self):
        if self.group is None:
            return
        sel = self.exp_table.selection()
        if not sel:
            messagebox.showinfo('Select Expense', 'Choose an expense to remove.')
            return
        idx = self.exp_table.index(sel[0])
        if 0 <= idx < len(self.group.expenses):
            self.group.expenses.pop(idx)
            self._refresh_expenses()
            self._refresh_balances()

    # === File Operations ===
    def open_file(self):
        path = filedialog.askopenfilename(defaultextension='.json', filetypes=[('JSON files', '*.json')])
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.app_data = AppData.from_json(data)
            self.current_file = path
            self.group = None
            self.current_group_index = None
            self.refresh_groups_dropdown()
            self._refresh_all()
        except Exception as e:
            messagebox.showerror('Open Failed', str(e))

    def save_file(self):
        if not self.current_file:
            return self.save_file_as()
        try:
            with open(self.current_file, 'w', encoding='utf-8') as f:
                json.dump(self.app_data.to_json(), f, indent=2)
        except Exception as e:
            messagebox.showerror('Save Failed', str(e))

    def save_file_as(self):
        path = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON files', '*.json')])
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.app_data.to_json(), f, indent=2)
            self.current_file = path
        except Exception as e:
            messagebox.showerror('Save Failed', str(e))

    # === Refresh UI ===
    def _refresh_all(self):
        self._refresh_members()
        self._refresh_expenses()
        self._refresh_balances()
        self.refresh_groups_dropdown()

    def _refresh_members(self):
        self.members_list.delete(0, tk.END)
        if self.group:
            for m in self.group.members:
                self.members_list.insert(tk.END, f"{m.name} — {m.phone}")
            self.payer_combo['values'] = [m.name for m in self.group.members]
            if self.group.members:
                self.payer_combo.current(0)
        else:
            self.payer_combo.set('')
            self.payer_combo['values'] = []

    def _refresh_expenses(self):
        for item in self.exp_table.get_children():
            self.exp_table.delete(item)
        if self.group:
            for i, exp in enumerate(self.group.expenses):
                payer = self.group.members[exp.payer_index].name if self.group.members else 'N/A'
                tag = 'oddrow' if i % 2 else 'evenrow'
                self.exp_table.insert('', tk.END, values=(exp.timestamp, payer, f"₹{exp.amount}", exp.description), tags=(tag,))

    def _refresh_balances(self):
        for item in self.balances_table.get_children():
            self.balances_table.delete(item)
        if not self.group:
            return
        bals = compute_balances(self.group)
        transfers = min_cash_flow(bals)
        for i, amt in bals.items():
            name = self.group.members[i].name if i < len(self.group.members) else str(i)
            tag = 'positive' if amt > 0 else 'negative' if amt < 0 else ''
            self.balances_table.insert('', tk.END, values=(name, money(amt)), tags=(tag,))
        if transfers:
            self.balances_table.insert('', tk.END, values=("", ""))
            self.balances_table.insert('', tk.END, values=("Settlements", ""), tags=())
            for a, b, v in transfers:
                na = self.group.members[a].name
                nb = self.group.members[b].name
                self.balances_table.insert('', tk.END, values=(f"{na} → {nb}", f"₹{money(v)}"))

    def _set_status(self, msg: str):
        self.status_var.set(msg)

def main():
    root = tk.Tk()
    app = SplitwiseTk(root)
    root.title("Splitwise — Multi-group with Global Members")
    root.mainloop()

if __name__ == '__main__':
    main()
