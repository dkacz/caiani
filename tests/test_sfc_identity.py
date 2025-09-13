from inequality_innovation.sfc.ledger import Ledger


def setup_basic_ledger() -> Ledger:
    L = Ledger()
    # Register minimal accounts for sectors
    L.add_account("HH:Deposits", sector="Households", kind="asset")
    L.add_account("Firms:Deposits", sector="Firms", kind="asset")
    L.add_account("Banks:Deposits", sector="Banks", kind="liability")
    L.add_account("Banks:Loans", sector="Banks", kind="asset")
    L.add_account("Firms:Loans", sector="Firms", kind="liability")
    return L


def test_double_entry_balance():
    L = setup_basic_ledger()
    # Create deposits via bank to firms: bank deposit liability vs firm deposit asset
    L.post("Firms:Deposits", "Banks:Deposits", 100.0, {"t": 0, "desc": "deposit creation"})
    # Record loan asset at bank vs loan liability at firm
    L.post("Banks:Loans", "Firms:Loans", 100.0, {"t": 0, "desc": "loan issued"})
    assert L.check_period_identity()  # global double-entry holds
    assert L.check_sector_identities()  # A = L + NW by sector holds in this toy setup
