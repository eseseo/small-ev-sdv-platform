"""Apply readable shared presentation without changing safety decisions or diagram labels."""
import re

def apply(d,outputs):
 for f in d.glob('*.html'):
  if f not in outputs:outputs[f]=f.read_text()
 for f,s in list(outputs.items()):
  if f.suffix!='.html':continue
  s=re.sub(r'<!-- READABILITY:START -->.*?<!-- READABILITY:END -->','',s,flags=re.S)
  style='<!-- READABILITY:START --><link rel="stylesheet" href="/readability.css"><script src="/readability.js" defer></script><!-- READABILITY:END -->'
  if '</head>' in s:s=s.replace('</head>',style+'</head>',1)
  elif '<main' in s:s=s.replace('<main',style+'<main',1)
  else:s=style+s
  outputs[f]=s
