"""Render the public GitHub calendar as a looping arcade scoreboard."""
import json
import subprocess
from itertools import groupby
from PIL import Image, ImageDraw, ImageFont

query = """{user(login:"harveybuan"){
  contributionsCollection {contributionCalendar {
    totalContributions weeks {contributionDays {weekday contributionCount}}
  }}
}}"""
data = json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+query]))
calendar = data['data']['user']['contributionsCollection']['contributionCalendar']
weeks = calendar['weeks']
cells = {(i,day['weekday']):day['contributionCount']
         for i,w in enumerate(weeks) for day in w['contributionDays']}
total = calendar['totalContributions']
assert 360 <= len(cells) <= 378 and sum(cells.values()) == total
runs = [len(list(days)) for active,days in groupby(cells.values(),bool) if active]
scores = [('Contributions',total),('Active days',sum(runs)),('Best streak',f'{max(runs,default=0)} days')]
print(scores)
ink = '#151432'
colors = ['#302859','#7451b9','#cd64bc','#ff809f','#ffcf89']
board = Image.new('RGB',(960,248),ink)
d = ImageDraw.Draw(board)
for i,((label,value),color) in enumerate(zip(scores,['#ffcf89','#ff91be','#70f5dd'])):
    x = 160+320*i
    d.text((x,36),str(value),font=ImageFont.load_default(size=37),fill=color,anchor='mm')
    d.text((x,76),label,font=ImageFont.load_default(size=22),fill='#fff4d9',anchor='mm')
    if i:
        d.rectangle((x-161,22,x-159,79),fill=colors[1])
def point(p):
    return (480-len(weeks)*17//2+p[0]*17,107+p[1]*17)
def tile(draw,p,color):
    x,y = point(p)
    draw.rounded_rectangle((x,y,x+13,y+13),2,fill=color)
for p,n in cells.items():
    tile(d,p,colors[min(4,n.bit_length())])
# Sweep alternating rows to collect every active square.
route = [(x,r) for r in range(7) for x in (range(len(weeks)) if r%2==0 else reversed(range(len(weeks))))]
frames = []
for i,p in enumerate(route):
    tile(d,p,colors[0])
    frame = board.copy()
    draw = ImageDraw.Draw(frame)
    for j,q in enumerate(reversed(route[max(0,i-8):i+1])):
        tile(draw,q,(110-9*j,255-16*j,220-9*j))
    x,y = point(p)
    for v in (2,9):
        u = 9 if p[1]%2==0 else 2
        draw.rectangle((x+u,y+v,x+u+2,y+v+2),fill=ink)
    frames.append(frame)
frames[0].save('assets/score.gif',save_all=True,append_images=frames[1:],
               duration=[900]+[50]*(len(frames)-2)+[450],loop=0)
