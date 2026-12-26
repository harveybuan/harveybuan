"""Lifetime counters and a rolling daily calendar. Only aggregate activity goes into the GIF."""
import json
import subprocess
from datetime import datetime, timezone, date, timedelta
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
start = today - timedelta(days=364+(today.weekday()+1)%7)
cells = {divmod((day-start).days,7):n for day,n in days.items() if day>=start}
assert 365 <= len(cells) <= 371
print('Grid:',sum(cells.values()),'contributions on',sum(n>0 for n in cells.values()),'days')
runs = [len(list(g)) for active,g in groupby([days[d] for d in sorted(days)],bool) if active]
scores = [('Lifetime contributions',f'{sum(days.values()):,}'),('Active days',sum(runs)),('Best streak',f'{max(runs,default=0)} days')]
print(scores)
ink = '#151432'
colors = ['#302959','#106954','#119872','#35d494','#96ffbc']
board = Image.new('RGB',(960,302),ink)
d = ImageDraw.Draw(board)
for i,((label,value),color) in enumerate(zip(scores,['#ffcf89','#ff91be','#70f5dd'])):
    x = 160+320*i
    d.text((x,36),str(value),font=ImageFont.load_default(size=37),fill=color,anchor='mm')
    d.text((x,76),label,font=ImageFont.load_default(size=22),fill='#fff4d9',anchor='mm')
    if i:
        d.rectangle((x-161,22,x-159,79),fill="#493d79")
font = ImageFont.load_default(size=16)
for i,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
    d.text((15,139+i*16),label,font=font,fill='#d9d4f8',anchor='lm')
for x in range(51):
    day = start+timedelta(days=7*x)
    if day.day <= 7:
        d.text((62+x*16,111),day.strftime('%b'),font=font,fill='#d9d4f8',anchor='lm')
d.text((62,267),f'{sum(cells.values()):,} contributions  /  {start:%b %d, %Y} to {today:%b %d, %Y}',font=ImageFont.load_default(size=18),fill='#fff4d9',anchor='lm')
for x,label in [(735,'Less'),(869,'More')]:
    d.text((x,267),label,font=font,fill='#d9d4f8',anchor='lm')
for i,color in enumerate(colors):
    d.rounded_rectangle((782+i*16,261,794+i*16,273),2,fill=color)
def point(p):
    return (62+p[0]*16,133+p[1]*16)
def tile(draw,p,color):
    x,y = point(p)
    draw.rounded_rectangle((x,y,x+12,y+12),2,fill=color)
for p,n in cells.items():
    tile(d,p,colors[sum(n>=k for k in [1,3,6,12])])
# Traverse the occupied part of each week, weaving toward the next active day.
route = []
row = 3
for x in range(53):
    food = [y for y in range(7) if cells.get((x,y))]
    target = (max(food) if x%2 else min(food)) if food else row
    if x==52:
        target = min(target,(today.weekday()+1)%7)
    step = 1 if target>=row else -1
    route.extend((x,y) for y in range(row,target+step,step) if (x,y) in cells)
    row = target
frames = []
for i,p in enumerate(route):
    frame = board.copy()
    draw = ImageDraw.Draw(frame)
    for j,q in enumerate(reversed(route[max(0,i-8):i+1])):
        tile(draw,q,(255-6*j,190-15*j,100+13*j))
    x,y = point(p)
    for v in (2,8):
        draw.rectangle((x+8,y+v,x+10,y+v+2),fill=ink)
    frames.append(frame)
frames[0].save('assets/score.gif',save_all=True,append_images=frames[1:],
               duration=[950]+[95]*(len(frames)-2)+[550],loop=0)
