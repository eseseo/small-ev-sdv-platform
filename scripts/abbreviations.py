"""Render a visible, page-specific glossary from one abbreviation dictionary."""
import re,json,html
from html.parser import HTMLParser
START='<!-- ABBREVIATIONS:START -->';END='<!-- ABBREVIATIONS:END -->'
class Text(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag in ('script','style'):self.skip+=1
 def handle_endtag(self,tag):
  if tag in ('script','style'):self.skip-=1
 def handle_data(self,data):
  if not self.skip:self.parts.append(data)
def terms(s,dictionary):
 p=Text();p.feed(s);text=' '.join(p.parts)
 return [k for k in dictionary if re.search(r'(?<![A-Za-z0-9_])'+re.escape(k)+r'(?![A-Za-z0-9_])',text)]
def apply(s,dictionary):
 s=re.sub(re.escape(START)+'.*?'+re.escape(END),'',s,flags=re.S)
 s=re.sub(r'<!-- ABBR-LINK:START -->.*?<!-- ABBR-LINK:END -->','',s,flags=re.S)
 keys=terms(s,dictionary)
 rows=''.join('<tr><th scope="row">'+html.escape(k)+'</th><td lang="en">'+html.escape(dictionary[k]['full_name'])+'</td><td>'+html.escape(dictionary[k]['meaning_ko'])+'</td></tr>' for k in keys)
 block=START+'<style>#page-abbreviations{scroll-margin-top:100px}#page-abbreviations th,#page-abbreviations td{font-size:16px!important;line-height:1.6;padding:14px;text-align:left;border-bottom:1px solid #d7e0ec}</style><section id="page-abbreviations" aria-label="약어 풀네임과 한글 뜻" style="margin:24px 0;padding:24px;background:#fff;border:1px solid #cbd6e6;border-radius:14px;color:#172940"><h2 style="font-size:24px">이 페이지 약어 · Full names</h2><p>본문·도면에 쓰인 약어의 영문 전체 이름과 한글 뜻입니다. PM처럼 문맥에 따라 뜻이 달라지는 항목은 설명을 함께 확인하세요.</p><div style="overflow:auto"><table style="width:100%;min-width:620px;border-collapse:collapse;font-size:16px"><thead><tr><th>약어</th><th>영문 전체 이름</th><th>한글 뜻</th></tr></thead><tbody>'+rows+'</tbody></table></div><p><a href="/abbreviations">전체 약어 사전 보기</a></p></section>'+END
 link='<!-- ABBR-LINK:START --><p style="padding:12px 0;font-size:16px"><a href="#page-abbreviations">이 페이지 약어 풀네임·한글 뜻</a> · <a href="/abbreviations">전체 약어 사전</a></p><!-- ABBR-LINK:END -->'
 if '<main' in s:
  pos=s.index('>',s.index('<main'))+1;s=s[:pos]+link+s[pos:]
 if '</main>' in s:return s.replace('</main>',block+'</main>',1)
 if '</body>' in s:return s.replace('</body>',block+'</body>',1)
 return s+block

def process_outputs(root,outputs):
 dictionary=json.loads((root/'abbreviations.json').read_text())
 for f in sorted(set(root.rglob('*.html')) | {f for f in outputs if f.suffix=='.html'}):
  if f.name=='abbreviations.html':continue
  outputs[f]=apply(outputs[f] if f in outputs else f.read_text(),dictionary)
 rows=''.join('<tr><th>'+html.escape(k)+'</th><td>'+html.escape(v['full_name'])+'</td><td>'+html.escape(v['meaning_ko'])+'</td></tr>' for k,v in dictionary.items())
 outputs[root/'abbreviations.html']='<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SDV 전체 약어 사전</title><style>body{margin:0;background:#eef3f8;color:#172940;font:17px/1.7 system-ui}main{max-width:1300px;margin:auto;padding:28px}table{border-collapse:collapse;background:white;width:100%}th,td{padding:14px;text-align:left;border-bottom:1px solid #d0daea}a{color:#2456aa}</style><main><a href="/">전체 문서</a><h1>전체 약어 사전</h1><p>약어 원본: abbreviations.json · 도면과 페이지는 이 사전에서 설명표를 생성합니다.</p><div style="overflow:auto"><table><thead><tr><th>약어</th><th>영문 전체 이름</th><th>한글 뜻</th></tr></thead><tbody>'+rows+'</tbody></table></div></main></html>'
