"""Generate a self-hosted contribution grid and scanner from GitHub GraphQL.
Only public contribution data and aggregate counts are written; no private repo names.
"""
import datetime as dt
import json
import os
import pathlib
import urllib.request
import xml.etree.ElementTree as ET

QUERY = """query($login:String!){
  user(login:$login){
    repositories(privacy:PUBLIC,ownerAffiliations:[OWNER]){totalCount}
    followers{totalCount}
    contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
    }
  }
}"""
def fetch():
    req=urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query":QUERY,"variables":{"login":"NullObserver"}}).encode(),
        headers={"Authorization":"Bearer "+os.environ["GITHUB_TOKEN"],
                 "Content-Type":"application/json","User-Agent":"NullObserver-profile"})
    with urllib.request.urlopen(req,timeout=30) as response:
        data=json.load(response)
    if data.get("errors"):
        raise RuntimeError("GitHub GraphQL returned errors")
    return data["data"]["user"]

def render(user):
    cal=user["contributionsCollection"]["contributionCalendar"]
    weeks=cal["weeks"]
    if not 1 <= len(weeks) <= 54:
        raise ValueError("Unexpected contribution calendar length")
    root=ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","width":"900","height":"240","viewBox":"0 0 900 240"})
    def node(tag,attrs,parent=root,text=None):
        el=ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
        el.text=text
        return el
    node("title",{},text="NullObserver GitHub contribution activity")
    node("rect",{"width":900,"height":240,"rx":14,"fill":"#0d131c"})
    def label(x,y,value,size=13,color="#aab7c6"):
        node("text",{"x":x,"y":y,"fill":color,"font-family":"Arial,sans-serif","font-size":size},text=str(value))
    label(24,28,"NØ / PUBLIC GITHUB ACTIVITY",13,"#75e5f5")
    label(24,57,f'{cal["totalContributions"]:,} contributions in the past year',20,"#f0f6fc")
    label(24,79,f'{user["repositories"]["totalCount"]} public repositories  /  {user["followers"]["totalCount"]} followers')
    palette=["#1b2935","#174652","#247a8b","#3cacc0","#75e5f5"]
    counts=[day["contributionCount"] for week in weeks for day in week["contributionDays"]]
    maximum=max(counts,default=1)
    for i,week in enumerate(weeks):
        for day in week["contributionDays"]:
            weekday=(dt.date.fromisoformat(day["date"]).weekday()+1)%7
            count=day["contributionCount"]
            level=0 if not count else min(4,1+int(3*count/max(1,maximum)))
            cell=node("rect",{"x":24+i*16,"y":94+weekday*16,"width":12,"height":12,"rx":2,"fill":palette[level]})
            node("title",{},cell,text=f'{day["date"]}: {count} contributions')
    scanner=node("rect",{"x":24,"y":92,"width":2,"height":112,"fill":"#75e5f5","opacity":".65"})
    node("animate",{"attributeName":"x","values":f'24;{24+(len(weeks)-1)*16};24',"dur":"18s","repeatCount":"indefinite"},scanner)
    label(24,224,"Source: GitHub contribution calendar • Public-token visibility • 12-month window",11)
    return ET.tostring(root,encoding="unicode")

if __name__=="__main__":
    svg=render(fetch())
    target=pathlib.Path("assets/activity/contributions.svg")
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(svg+"\n",encoding="utf-8")
