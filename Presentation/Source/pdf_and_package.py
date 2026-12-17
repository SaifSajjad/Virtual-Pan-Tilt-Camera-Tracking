from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
import zipfile,json,xml.etree.ElementTree as ET,csv,hashlib,shutil
base=Path.cwd();out=base/'Presentation'; stem='Virtual Pan-Tilt Camera Tracking — Semester Project'
pdf=out/(stem+'.pdf');c=Canvas(str(pdf),pagesize=(960,540),pageCompression=1)
c.setTitle('Virtual Pan-Tilt Camera Tracking Using Reinforcement Learning and Computer Vision')
c.setAuthor('Saif Ur Rehman; Syed Aun Ali Kazmi; Hafiz Muhammad Qasim')
for f in sorted((out/'Previews').glob('Slide-*.png')):
 c.drawImage(str(f),0,0,width=960,height=540);c.showPage()
c.save()
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
z=zipfile.ZipFile(out/(stem+'.pptx'))
for i in range(1,18):
 root=ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'))
 text=' '.join(root.findall('.//a:t',ns)[j].text or '' for j in range(len(root.findall('.//a:t',ns))))
 assert 'Suggested duration:' in text and 'Notes' in text,(i,text)
 assert root.findall('.//a:rPr[@b="1"]',ns),(i,'missing bold heading')
 assert root.findall('.//a:buChar',ns),(i,'missing native bullets')
assert sum(n.endswith('.xml') and n.startswith('ppt/slides/slide') and '/_rels/' not in n for n in z.namelist())==17
notes=json.loads((base/'.presentation-build/notes.json').read_text())
root=Path(r'C:\Users\jamsh\Documents\ChatGPT\RL project')
rows=list(csv.DictReader(open(root/'results/final_optimization/comparison_summary.csv')))
allrows={r['controller']:r for r in rows if r['pattern']=='all'}
b=allrows['Baseline'];i=allrows['Improved RL'];t=allrows['Efficient RL']
calc={k:float(v) for k,v in {
 'error_reduction_percent':100*(float(b['mean_error_px'])-float(i['mean_error_px']))/float(b['mean_error_px']),
 'loss_reduction_percent':100*(float(b['loss_rate'])-float(i['loss_rate']))/float(b['loss_rate']),
 'reward_increase_percent':100*(float(i['cumulative_reward'])-float(b['cumulative_reward']))/float(b['cumulative_reward']),
 'movement_increase_percent':100*(float(i['camera_movements'])-float(b['camera_movements']))/float(b['camera_movements']),
 'success_drop_pts':100*(float(b['success_rate'])-float(i['success_rate'])),
 'trial_movement_reduction_percent':100*(float(i['camera_movements'])-float(t['camera_movements']))/float(i['camera_movements'])}.items()}
(base/'.presentation-build/QA.json').write_text(json.dumps({'slides':17,'notes_verified':17,'planned_seconds':sum(n['seconds'] for n in notes),'calculations':calc},indent=2))
source=out/'Source';source.mkdir(exist_ok=True)
for f in ['build.mjs','assets.py','verify.mjs','pdf_and_package.py']:
 shutil.copy2(base/'.presentation-build'/f,source/f)
shutil.copytree(base/'.presentation-build/assets',source/'assets',dirs_exist_ok=True)
shutil.copy2(base/'.presentation-build/QA.json',source/'Evidence checks.json')
shutil.copy2(base/'.presentation-build/validation.json',source/'PowerPoint validation.json')
(source/'README.md').write_text('''# Presentation generation source

The deck uses JavaScript and @oai/artifact-tool. Diagrams, tables, text and the motion comparison chart are editable. The PDF is a high-resolution, static version made from final slide renders (2560 x 1440).

Build workspace: C:/Users/jamsh/Documents/7th semester/RL Project
Maintained project evidence: C:/Users/jamsh/Documents/ChatGPT/RL project

Scripts expect the installed Codex runtime under the user profile, the existing logo asset named in build.mjs, and the official Microsoft Aptos fonts in .presentation-build/fonts. Fonts were downloaded from https://www.microsoft.com/en-us/download/details.aspx?id=106087. Georgia uses the Windows system font.

Run assets.py with the project's Python 3.11 environment, then `node .presentation-build/build.mjs`. The PPTX finalizer writes a new output and refuses to overwrite an existing final file. Its direct PDF export is unavailable in this installed runtime, so run `node .presentation-build/verify.mjs` and then pdf_and_package.py with the Codex Python runtime. Preview generation and PDF packaging are separate from all training/evaluation code.

Speaker notes target 8 minutes 40 seconds excluding the live demonstration and questions. Slide 15 provides supplementary interface views. The results on slides 12 and 13 come exclusively from the final paired evaluation, not earlier test sets.

Design reference: C:/Users/jamsh/Downloads/Meerab Shahid Presentation.pptx. The adapted elements are its palette, Georgia cover/closing, burgundy presenter panel, Aptos body hierarchy, thin footer rule and restrained page numbers.

Screenshots: maintained results/stitch_redesign, render_1920x1080 views. These are actual Pygame renderer snapshots. The supplied native fullscreen screenshots were also inspected for consistency. Environment frames and colour mask were generated from the maintained environment, detector and frozen model without retraining.
''',encoding='utf-8')
with zipfile.ZipFile(out/'Slide Previews.zip','w',zipfile.ZIP_DEFLATED) as a:
 for f in sorted((out/'Previews').glob('*.png')):a.write(f,f.name)
with zipfile.ZipFile(out/'Presentation Source.zip','w',zipfile.ZIP_DEFLATED) as a:
 for f in source.rglob('*'):
  if f.is_file():a.write(f,f.relative_to(source))
print(json.dumps({'pdf_bytes':pdf.stat().st_size,'notes':17,'seconds':sum(n['seconds'] for n in notes),'calculations':calc},indent=2))
