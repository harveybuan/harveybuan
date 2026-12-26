"""One row per calendar year. Only aggregate activity goes into the GIF."""
import json
import subprocess
from datetime import datetime, timezone, date
from itertools import groupby
from PIL import Image, ImageDraw, ImageFont

today = datetime.now(timezone.utc).date()
years = list(range(2022, today.year + 1))
days = {}
rows = {}
for year in years:
    end = min(today, date(year, 12, 31))
    query = '''{user(login:"harveybuan"){contributionsCollection(
      from:"%d-01-01T00:00:00Z",to:"%sT23:59:59Z"){
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
    }}}''' % (year, end)
    data = json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+query]))
    cal = data['data']['user']['contributionsCollection']['contributionCalendar']
    counts = {date.fromisoformat(d['date']): d['contributionCount']
              for w in cal['weeks'] for d in w['contributionDays'] if d['date'].startswith(str(year))}
    assert len(counts) == (end-date(year,1,1)).days+1
    rows[year] = sum(counts.values())
    assert rows[year] == cal['totalContributions']
    days.update(counts)
print(rows)
cells = {}
for day,n in sorted(days.items()):
    p = ((day-date(day.year,1,1)).days//7, years.index(day.year))
    cells[p] = cells.get(p,0)+n
runs = [len(list(g)) for active,g in groupby([days[d] for d in sorted(days)],bool) if active]
scores = [('Lifetime contributions',f'{sum(days.values()):,}'),('Active days',sum(runs)),('Best streak',f'{max(runs,default=0)} days')]
print(scores)
ink = '#151432'
colors = ['#302859','#7451b9','#cd64bc','#ff809f','#ffcf89']
board = Image.new('RGB',(960,124+len(years)*25),ink)
d = ImageDraw.Draw(board)
for i,((label,value),color) in enumerate(zip(scores,['#ffcf89','#ff91be','#70f5dd'])):
    x = 160+320*i
    d.text((x,36),str(value),font=ImageFont.load_default(size=37),fill=color,anchor='mm')
    d.text((x,76),label,font=ImageFont.load_default(size=22),fill='#fff4d9',anchor='mm')
    if i:
        d.rectangle((x-161,22,x-159,79),fill=colors[1])
for i,y in enumerate(years):
    for x,v in [(34,y),(920,rows[y])]:
        d.text((x,115+i*25),str(v),fill='#fff4d9',font=ImageFont.load_default(size=18),anchor='mm')
def point(p):
    return (66+p[0]*15,109+p[1]*25)
def tile(draw,p,color):
    x,y = point(p)
    draw.rounded_rectangle((x,y,x+12,y+12),2,fill=color)
for p,n in cells.items():
    tile(d,p,colors[sum(n>=k for k in [1,5,15,35])])
route = [(x,r) for r in range(len(years)) for x in (range(53) if r%2==0 else reversed(range(53))) if (x,r) in cells]
frames = []
for i,p in enumerate(route):
    tile(d,p,colors[0])
    frame = board.copy()
    draw = ImageDraw.Draw(frame)
    for j,q in enumerate(reversed(route[max(0,i-8):i+1])):
        tile(draw,q,(110-9*j,255-16*j,220-9*j))
    x,y = point(p)
    for v in (2,8):
        u = 8 if p[1]%2==0 else 2
        draw.rectangle((x+u,y+v,x+u+2,y+v+2),fill=ink)
    frames.append(frame)
frames[0].save('assets/score.gif',save_all=True,append_images=frames[1:],
               duration=[2500]+[65]*(len(frames)-2)+[350],loop=0)
