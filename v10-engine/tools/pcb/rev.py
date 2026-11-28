"""Which board revision the PCB scripts work on. PCB_REV=A (default) is the board ordered
on 2026-11-24 and lives in pcb/; never rebuild it (its Gerbers are the record of what was
made). PCB_REV=B is the draft for the next order and lives in pcb/revB/."""
import os

REV = os.environ.get("PCB_REV", "A").upper()


def pcb_dir(root):
    return os.path.join(root, "pcb") if REV == "A" else os.path.join(root, "pcb", "rev" + REV)
