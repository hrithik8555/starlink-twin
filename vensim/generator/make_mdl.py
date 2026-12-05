"""Regenerate the Vensim .mdl files from equations.py. Run from this folder: python make_mdl.py

Then add the diagram: python make_sketch_views.py ../starlink_dt_equations.mdl ../starlink_dt_model.mdl"""
from equations import VIEWS

def fmt(name, kind, eq, units, note):
    note = note.replace('|', '/').replace('~', '-')
    if kind == 'stock':
        net, init = eq
        return f"{name}= INTEG (\n\t{net},\n\t\t{init})\n\t~\t{units}\n\t~\t{note}\n\t|\n"
    if kind == 'lookup':
        rng, pts = eq
        return f"{name}(\n\t{rng}," + ",".join(f"({x},{y})" for x, y in pts) + f")\n\t~\t{units}\n\t~\t{note}\n\t|\n"
    return f"{name}=\n\t{eq}\n\t~\t{units}\n\t~\t{note}\n\t|\n"

CONTROL = """
********************************************************
\t.Control
********************************************************~
\t\tSimulation Control Parameters
\t|

FINAL TIME  = 96
\t~\tMonth
\t~\tDec 2028 (t = 0 is Jan 2021).
\t|

INITIAL TIME  = 0
\t~\tMonth
\t~\tJan 2021.
\t|

SAVEPER  = 
        TIME STEP
\t~\tMonth [0,?]
\t~\t
\t|

TIME STEP  = 0.125
\t~\tMonth [0,?]
\t~\tVerified converged (under 1% change at 0.0625).
\t|
"""

def build(path):
    out = ["{UTF-8}"]
    for title, ents in VIEWS:
        for name, kind, eq, units, note in ents:
            out.append(fmt(name, kind, eq, units, note))
    open(path, 'w').write("\n".join(out) + CONTROL)

if __name__ == '__main__':
    build('../starlink_dt_equations.mdl'); print('written')
