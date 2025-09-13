from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class Account:
    name: str
    sector: str
    kind: str  # 'asset' | 'liability' | 'equity'


@dataclass
class Posting:
    debit: str
    credit: str
    amount: float
    meta: dict


@dataclass
class Ledger:
    entries: List[Posting] = field(default_factory=list)
    balances: Dict[str, float] = field(default_factory=dict)
    accounts: Dict[str, Account] = field(default_factory=dict)

    def add_account(self, name: str, sector: str, kind: str):
        self.accounts[name] = Account(name=name, sector=sector, kind=kind)
        self.balances.setdefault(name, 0.0)

    def post(self, debit: str, credit: str, amount: float, meta: dict | None = None):
        if debit not in self.accounts or credit not in self.accounts:
            raise KeyError("Both debit and credit accounts must be registered before posting")
        self.entries.append(Posting(debit=debit, credit=credit, amount=amount, meta=meta or {}))
        self.balances[debit] = self.balances.get(debit, 0.0) + amount
        self.balances[credit] = self.balances.get(credit, 0.0) - amount

    def check_period_identity(self) -> bool:
        # Double-entry: sum of all balances must be zero
        return abs(sum(self.balances.values())) < 1e-9

    def trial_balance_by_sector(self) -> Dict[str, Dict[str, float]]:
        sectors: Dict[str, Dict[str, float]] = {}
        for acc_name, acc in self.accounts.items():
            bal = self.balances.get(acc_name, 0.0)
            sec = sectors.setdefault(acc.sector, {"assets": 0.0, "liabilities": 0.0, "equity": 0.0})
            if acc.kind == "asset":
                sec["assets"] += bal
            elif acc.kind == "liability":
                # Liabilities carry credit (negative) balances in our sign convention
                sec["liabilities"] += -bal
            elif acc.kind == "equity":
                sec["equity"] += -bal
        return sectors

    def check_sector_identities(self, tol: float = 1e-9) -> bool:
        sectors = self.trial_balance_by_sector()
        for sec, vals in sectors.items():
            assets = vals.get("assets", 0.0)
            liabilities = vals.get("liabilities", 0.0)
            equity = vals.get("equity", 0.0)
            if abs(assets - (liabilities + equity)) > tol:
                return False
        return True
