# fifo_pager.py
"""
FIFO Page Replacement simulator
- Input: CSV or Excel file with a single row or single column of page references,
         OR pass a reference string directly as a comma-separated string.
- Frame count: integer (3..8)
- Output: prints trace table, total page faults, and page fault rate.
- Also can write results to CSV output file.
 
Usage examples:
  python fifo_pager.py --csv refs.csv --frames 3
  python fifo_pager.py --refs "7,0,1,2,0,3,0,4,2,3,0,3,2" --frames 3
  python fifo_pager.py --csv refs.csv --frames 4 --out results.csv
"""
 
import argparse
import csv
import sys
 
def read_refs_from_csv(path):
    refs = []
    try:
        import pandas as pd
        df = pd.read_csv(path, header=None)
        # Flatten: accept one row or one column or one cell containing comma-separated
        if df.shape[0] == 1:
            row = df.iloc[0].dropna().astype(str).tolist()
            # if single cell and contains commas, split
            if len(row) == 1 and ',' in row[0]:
                refs = [int(x.strip()) for x in row[0].split(',') if x.strip()!='']
            else:
                refs = [int(x) for x in row]
        elif df.shape[1] == 1:
            refs = [int(x) for x in df.iloc[:,0].dropna().astype(int).tolist()]
        else:
            # take first row
            row = df.iloc[0].dropna().astype(int).tolist()
            refs = row
    except Exception:
        # fallback simple CSV parser
        with open(path, newline='') as f:
            reader = csv.reader(f)
            rows = list(reader)
            if len(rows) == 0:
                return []
            if len(rows) == 1:
                r = rows[0]
                if len(r) == 1 and ',' in r[0]:
                    refs = [int(x.strip()) for x in r[0].split(',') if x.strip()!='']
                else:
                    refs = [int(x) for x in r]
            else:
                # take first column
                col = [r[0] for r in rows if r and r[0] != '']
                refs = [int(x) for x in col]
    return refs
 
def fifo_simulate(refs, frames):
    """
    Perform FIFO simulation.
    Returns:
      trace: list of dicts for each step: { 'ref':r, 'frame_state':[...], 'fault':True/False }
      total_faults: int
    """
    if frames < 1:
        raise ValueError("frames must be >=1")
    frame_list = []        # holds current pages in frames in FIFO order (oldest at index 0)
    trace = []
    faults = 0
 
    for r in refs:
        step = {'ref': r, 'frame_state': None, 'fault': False}
        if r in frame_list:
            # hit -> no change to FIFO order (for pure FIFO we do not move on hits)
            step['fault'] = False
        else:
            # miss -> page fault
            faults += 1
            step['fault'] = True
            if len(frame_list) < frames:
                # empty frame available
                frame_list.append(r)
            else:
                # evict oldest (index 0)
                frame_list.pop(0)
                frame_list.append(r)
        # For printing purposes, we want a snapshot of frames: fill remaining slots with '-'
        snapshot = frame_list.copy()
        # show exactly 'frames' slots: pad left with '-' (older frames are left)
        snapshot = snapshot + ['-'] * (frames - len(snapshot))
        step['frame_state'] = snapshot.copy()
        trace.append(step)
    return trace, faults
 
def print_trace(trace, frames):
    header = ["Ref"] + [f"F{i+1}" for i in range(frames)] + ["Fault"]
    print("\t".join(header))
    for t in trace:
        row = [str(t['ref'])] + [str(x) for x in t['frame_state']] + [("Y" if t['fault'] else " ")]
        print("\t".join(row))
 
def write_results_csv(trace, frames, total_faults, outpath):
    with open(outpath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Ref"] + [f"F{i+1}" for i in range(frames)] + ["Fault"])
        for t in trace:
            writer.writerow([t['ref']] + [x for x in t['frame_state']] + [("Y" if t['fault'] else "")])
        writer.writerow([])
        writer.writerow(["Total page faults", total_faults])
        rate = total_faults / len(trace) if len(trace)>0 else 0.0
        writer.writerow(["Page fault rate", f"{rate:.4f}"])
 
def main():
    ap = argparse.ArgumentParser(description="FIFO page replacement simulator")
    ap.add_argument('--csv', help='CSV file path with reference string')
    ap.add_argument('--refs', help='Comma-separated refs, e.g. "7,0,1,2,0,3"', type=str)
    ap.add_argument('--frames', help='Number of frames (3..8)', type=int, required=True)
    ap.add_argument('--out', help='Optional output CSV for trace')
    args = ap.parse_args()
 
    if args.frames < 3 or args.frames > 8:
        print("Frame number must be between 3 and 8 (inclusive).", file=sys.stderr)
        sys.exit(2)
 
    refs = []
    if args.csv:
        refs = read_refs_from_csv(args.csv)
    elif args.refs:
        refs = [int(x.strip()) for x in args.refs.split(',') if x.strip()!='']
    else:
        print("Provide --csv or --refs", file=sys.stderr)
        sys.exit(2)
 
    if len(refs) == 0:
        print("No references found.", file=sys.stderr)
        sys.exit(2)
    if len(refs) > 20:
        print("Reference string longer than 20 entries; cropping to first 20 entries.")
        refs = refs[:20]
 
    trace, faults = fifo_simulate(refs, args.frames)
    print_trace(trace, args.frames)
    total_steps = len(trace)
    rate = faults / total_steps
    print("\nTotal references:", total_steps)
    print("Total page faults:", faults)
    print("Page fault rate: {:.4f} ({}/{})".format(rate, faults, total_steps))
    if args.out:
        write_results_csv(trace, args.frames, faults, args.out)
        print("Wrote results to", args.out)
 
if __name__ == "__main__":
    main()
