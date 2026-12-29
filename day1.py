from pathlib import Path
import csv, statistics, math
root=Path(__file__).resolve().parent
groups={}
with (root/'runs.csv').open() as file:
    for row in csv.DictReader(file):
        if row['task'] != 'EP':
            continue
        hardware=row['hardware']
        seconds=float(row['seconds'])
        assert math.isfinite(seconds) and seconds>0
        groups.setdefault(hardware,[]).append(seconds)

# Change this threshold and run again. A flag is not proof of a fault.
threshold=2.0
for hardware,times in sorted(groups.items()):
    typical=statistics.median(times)
    flagged=sum(t>threshold for t in times)
    print(f'{hardware}: {len(times)} runs, median {typical:.3f} seconds, {flagged} above {threshold}s ({flagged/len(times):.1%})')
print('Total runs:',sum(len(times) for times in groups.values()))
