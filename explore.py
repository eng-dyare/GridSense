"""Export aggregate held-out results as a standalone HTML file."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GridSense | CPU slowdown study</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f8;color:#142e46;font:16px/1.5 system-ui}
main{max-width:1000px;margin:auto;padding:5vw 4vw}h1{font:600 clamp(28px,5vw,46px)/1.13 Georgia;margin:14px 0}
header{font-weight:700;letter-spacing:.14em;color:#00736b;font-size:13px}p{max-width:75ch}
form{display:flex;gap:16px;flex-wrap:wrap;margin:28px 0 20px}label{font-size:14px;flex:1 1 130px;font-weight:600}
select{display:block;width:100%;padding:10px;margin-top:6px;border:1px solid #a4b5be;border-radius:6px;background:white;color:inherit;font:inherit}
article{padding:22px;background:#fff;border:1px solid #dae4e8;border-radius:10px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:12px 4px;border-bottom:1px solid #dae4e8}th:first-child,td:first-child{text-align:left}
td:nth-child(2){width:32%}i{display:block;background:#e1efef;border-radius:4px}b{display:block;height:13px;background:#087972;border-radius:4px}
small,footer{color:#475e73}footer{margin-top:24px;font-size:14px}a{color:#056463}
@media(max-width:650px){td:nth-child(2),th:nth-child(2){display:none}article{padding:10px}table{font-size:13px}}
</style><main><header>GRIDSENSE &nbsp; / &nbsp; CLOUDLAB V6</header>
<h1>Which slowdowns trigger an alert?</h1>
<p>Compare six detectors on the same test runs. Switch from EP to CG to see whether the result holds for a different workload.</p>
<form>
<label>Workload<select id="task"><option>EP</option><option>CG</option></select></label>
<label>Hardware<select id="hardware"><option value="all">All families</option><option>c220g1</option><option>c220g5</option><option>xl170</option></select></label>
<label>Added time<select id="delay"><option value="0">Unchanged</option><option value="0.5">0.5%</option><option value="1">1%</option><option selected value="2">2%</option><option value="5">5%</option><option value="10">10%</option><option value="20">20%</option></select></label>
<label>Test fold<select id="fold"><option value="all">All folds</option><option>0</option><option>1</option><option>2</option><option>3</option><option>4</option></select></label>
</form><article aria-live="polite"><strong id="summary"></strong>
<table><thead><tr><th>Method</th><th>0 to 100%</th><th>Flagged</th><th>Count</th><th>New flags</th></tr></thead><tbody id="chart"></tbody></table>
<p><small>New flags count copies that crossed the threshold after adding time. The percentage uses all selected runs, including those already flagged.</small></p></article>
<p id="note"></p><footer>Real benchmark times, simulated delays. The original runs have no confirmed fault labels. <a href="https://github.com/eng-dyare/GridSense">Methods and code</a></footer></main>
<script>
const rows=DATA;
const el=id=>document.getElementById(id);
function refresh(){
  const items=rows.filter(r=>['task','hardware','delay','fold'].every(k=>r[k]===el(k).value));
  el('summary').textContent=Number(items[0].runs).toLocaleString('en-US')+' test runs per method';
  el('chart').innerHTML=items.map(r=>'<tr><td>'+r.method+'</td><td><i><b style="width:'+r.pct+'%"></b></i></td><td>'+Number(r.pct).toFixed(2)+'%</td><td>'+r.flags+'</td><td>'+r.new_flags+'</td></tr>').join('');
  const a=items.find(r=>r.method==='Group rules'),h=items.find(r=>r.method==='History rule');
  const d=h.flags-a.flags;
  el('note').textContent=d===0?'The history and family rules flag the same number of runs.':'The history rule flags '+Math.abs(d)+(d>0?' more':' fewer')+' runs than the family rule in this selection.';
}
document.querySelector('form').onchange=refresh;
refresh();
</script></html>"""


def export():
    with (ROOT / "results" / "scores.csv").open() as file:
        rows = list(csv.DictReader(file))
    data = json.dumps(rows, separators=(",", ":")).replace("<", r"\u003c")
    (ROOT / "Explore.html").write_text(PAGE.replace("DATA", data), encoding="utf-8")


if __name__ == "__main__":
    export()
