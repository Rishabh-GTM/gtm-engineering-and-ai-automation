"""Load clearly marked EXAMPLE data (is_example=true). Safe to re-run."""
from datetime import date
from .db import SessionLocal
from .models import Supplier, Opportunity, OpportunityLine
from .examples import example_draft, example_prospectus

SUPPLIERS_ON_BENCH = [("Example Aero Parts Co", "0EXMP", 96.5), ("Example Defense Supply LLC", "0EXM2", 88.0),
                      ("Example Precision Machining", "0EXM3", 72.0)]


def seed():
    db = SessionLocal()
    if db.query(Opportunity).filter_by(is_example=True).count():
        print("example data already present")
        return
    for n, cage, otd in SUPPLIERS_ON_BENCH:
        db.add(Supplier(name=n, cage=cage, on_time_delivery_pct=otd, is_example=True, notes="EXAMPLE DATA"))
    specs = [("EXAMPLE Client Requirement - test adapters", "intake", None, None),
             ("EXAMPLE Client Requirement - spares, 3 parts", "in_review", example_draft(), None),
             ("EXAMPLE Client Requirement - price list", "gate_a_queue", example_draft(), example_prospectus())]
    for i, (title, status, draft, pros) in enumerate(specs):
        o = Opportunity(title=title, client="Example Defense Client", status=status, draft=draft, prospectus=pros,
                        rfq_number="REQ-US-DEF-2026-EXAMPLE", draft_confirmed=status == "gate_a_queue",
                        due_date=date(2026, 12, 1 + i), est_revenue=48750, is_example=True)
        db.add(o)
        db.flush()
        o.ga_code = f"GA-EX{o.id:03d}"
        if draft:
            for p in draft["NSN Part Number Extract"]["nsn_part_number_pairs"]:
                db.add(OpportunityLine(opportunity_id=o.id, nsn=p["nsn"], part_number=p["part_number"].replace("PN: ", ""),
                                       quantity=p["quantity"]))
    db.commit()
    print("seeded example data")


if __name__ == "__main__":
    seed()
