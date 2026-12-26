"""Generate public profile milestones. Run with the repository's GITHUB_TOKEN."""
import datetime as dt
import json
import subprocess
from pathlib import Path

query = """
query($cursor:String){
  user(login:"LoloREIN"){
    createdAt
    repositories(first:100,after:$cursor,privacy:PUBLIC,ownerAffiliations:[OWNER],isFork:false){
      pageInfo{hasNextPage endCursor}
      nodes{stargazerCount languages(first:100){nodes{name}}}
    }
    contributionsCollection{
      contributionCalendar{weeks{contributionDays{contributionCount}}}
    }
  }
}
"""
def public_count(endpoint, extra=""):
    result = json.loads(subprocess.check_output([
        "gh", "api", "-X", "GET", "search/"+endpoint,
        "-f", "q=author:LoloREIN is:public"+extra, "-F", "per_page=1"
    ]))
    if result["incomplete_results"]:
        raise RuntimeError("Incomplete GitHub search")
    return result["total_count"]

repos = []
args = ['gh','api','graphql','-f','query='+query]
while True:
    user = json.loads(subprocess.check_output(args))['data']['user']
    page = user['repositories']
    repos.extend(page['nodes'])
    if not page['pageInfo']['hasNextPage']:
        break
    args = args[:5]+['-f','cursor='+page['pageInfo']['endCursor']]

created = dt.date.fromisoformat(user['createdAt'][:10])
today = dt.datetime.now(dt.timezone.utc).date()
years = today.year-created.year - ((today.month,today.day)<(created.month,created.day))
activity = user['contributionsCollection']
run = best = 0
for week in activity['contributionCalendar']['weeks']:
    for day in week['contributionDays']:
        run = run+1 if day['contributionCount'] else 0
        best = max(best,run)
languages = {lang['name'] for repo in repos for lang in repo['languages']['nodes']}
if not repos:
    raise ValueError('Missing repository data')

# Each threshold lights one of the five trail markers.
awards = [
 ('Explorer',len(repos),'repos',[1,5,10,25,50],'M3 40 21 9 31 26 37 16 51 40Z M15 20 21 25 26 19 M25 36 31 26'),
 ('Builder',public_count('commits'),'public commits',[1,50,200,500,1000],'M17 12 3 26 17 40 M35 12 49 26 35 40 M31 5 21 47'),
 ('Stargazer',sum(r['stargazerCount'] for r in repos),'stars',[1,5,20,50,100],'M26 3 32 19 49 20 36 31 40 48 26 38 12 48 16 31 3 20 20 19Z'),
 ('Collaborator',public_count('issues',' is:pr'),'public PRs',[1,10,30,75,150],'M11 16V36 M41 36V22Q41 11 30 11H22L29 4M22 11 29 18 M6 11a5 5 0 1 0 10 0a5 5 0 1 0-10 0 M6 41a5 5 0 1 0 10 0a5 5 0 1 0-10 0 M36 41a5 5 0 1 0 10 0a5 5 0 1 0-10 0'),
 ('Consistency',best,'best streak · days',[1,3,7,14,30],'M25 48C3 48 4 25 16 17Q14 25 21 26Q31 18 24 3Q39 10 37 25L42 18C54 40 35 48 25 48Z M25 47Q14 42 27 30Q38 43 25 47'),
 ('Polyglot',len(languages),'languages',[1,3,6,10,20],'M4 26a22 22 0 1 0 44 0a22 22 0 1 0-44 0 M4 26H48 M26 4C11 13 11 39 26 48C41 39 41 13 26 4Z M9 13Q26 20 43 13 M9 39Q26 32 43 39'),
 ('Pioneer',years,'years',[1,2,3,5,10],'M4 26a22 22 0 1 0 44 0a22 22 0 1 0-44 0 M38 13 30 30 14 39 22 22Z M22 22 30 30')
]
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 284" width="1190" height="284" font-family="Inter,Arial,sans-serif" text-anchor="middle">
<rect width="1190" height="284" rx="22" fill="#F8F3E9"/>''']
for i,(name,value,label,steps,path) in enumerate(awards):
    level = sum(value>=x for x in steps)
    print(name,value,level)
    svg.append(f'''<g transform="translate({85+170*i} 0)">
<title>{name} · {value} {label} · level {level}/5</title>
<path fill="#30312C" d="M-27 91V159L0 144 27 159V91Z"/>
<path fill="#D8D3C5" d="M-20 100V149L-16 147V100 M20 100V149L16 147V100"/>
<circle cy="79" r="54" fill="#59652D"/>
<circle cy="79" r="48" fill="none" stroke="#F8F3E9" opacity=".65"/>
<path transform="translate(-26 53)" d="{path}" fill="none" stroke="#F8F3E9" stroke-width="3.3" stroke-linejoin="round" stroke-linecap="round"/>
<text y="187" fill="#30312C" font-size="20" font-weight="700">{name}</text>
<text y="218" fill="#59652D" font-size="26" font-weight="bold">{value:,}</text>
<text y="239" fill="#30312C" font-size="15">{label}</text>''')
    for j in range(5):
        color = '#59652D' if j<level else '#D8D3C5'
        svg.append(f'<rect x="{18*j-43}" y="255" width="14" height="5" rx="2" fill="{color}"/>')
    svg.append('</g>')
Path('assets/trophies.svg').write_text('\n'.join(svg+['</svg>','']))
