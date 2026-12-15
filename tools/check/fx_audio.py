"""运行时音频/特效资源清单校验；不代替画面与听感审片。"""

import argparse, hashlib, json, math, wave
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def check_atlases(effects):
    textures = {}
    counts = {'clips': 0, 'effects': 0}

    def verify(clip, label, group):
        texture = clip['texture']
        if group == 'effects' and not texture.startswith('res://assets/fx/phase3/'):
            raise ValueError(f'{label} 特效图集必须位于 assets/fx/phase3/ 下 {texture}')
        source = clip.get('authoring_source')
        if source and not (ROOT / source.removeprefix('res://')).is_file():
            raise ValueError(f'{label} 制作来源缺失 {source}')
        path = ROOT / texture.removeprefix('res://')
        if texture not in textures:
            if not texture.startswith('res://assets/') or path.resolve() != path or not path.is_file():
                raise ValueError(f'{label} 图集缺失或路径无效 {texture}')
            sidecar = path.with_suffix(path.suffix + '.import')
            if f'source_file="{texture}"' not in sidecar.read_text('utf-8-sig').splitlines():
                raise ValueError(f'{label} 导入记录与图集不符 {texture}')
            with Image.open(path) as image:
                textures[texture] = (image.size, hashlib.sha256(path.read_bytes()).hexdigest())
        (width, height), digest = textures[texture]
        if clip.get('atlas_sha256') != digest:
            raise ValueError(f'{label} 图集 SHA-256 缺失或不符 {texture}')
        if not clip['rects']:
            raise ValueError(f'{label} 图集无帧 {texture}')
        for index, (left, top, frame_width, frame_height) in enumerate(clip['rects']):
            if not (0 <= left < left + frame_width <= width and 0 <= top < top + frame_height <= height):
                raise ValueError(f'{label} 第 {index} 帧超出图集 {texture}')
        counts[group] += 1

    for manifest in sorted((ROOT / 'assets/fighters').glob('*/animations/manifest.json')):
        for name, clip in read(manifest)['clips'].items():
            verify(clip, f'{manifest.parent.parent.name}/{name}', 'clips')
    for registry in (effects, read(ROOT / 'content/presentation/impact_effects.json')):
        for name, clip in registry.items():
            verify(clip, name, 'effects')
            for level, variant in clip.get('variants', {}).items():
                verify(variant, f'{name}/{level}', 'effects')
            for fighter, variants in clip.get('beam_fighter_variants', {}).items():
                for level, variant in variants.items():
                    verify(variant, f'{name}/{fighter}/{level}', 'effects')
    return {**counts, 'textures': len(textures)}


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--output-dir', type=Path, default=ROOT/'reports')
 output=(parser.parse_args().output_dir/'fx-audio-resources.json').resolve()
 if not output.is_relative_to(ROOT/'reports'):parser.error('输出路径须位于项目 reports 目录内')
 records=read(ROOT/'content/audio/sources.json')['records'];ids=set();metrics=[]
 for record in records:
  # 已明确不接入运行时的历史/原创记录不参与运行时音频资源硬门。
  if record.get('deprecated_for_runtime'):continue
  path=ROOT/record['path'].removeprefix('res://');assert path.is_file(),path
  assert record['id'] not in ids;ids.add(record['id'])
  assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256'],path
  with wave.open(str(path)) as f:
   seconds=f.getnframes()/f.getframerate();channels=f.getnchannels()
   assert channels in (1,2) and f.getsampwidth()==2,path
   data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')
  assert abs(seconds-record['duration_seconds'])<.001
  assert np.max(np.abs(data.astype(np.int32)))>100 and np.max(np.abs(data.astype(np.int32)))<32700
  # 当前原剧整句保留双声道；无LUFS实测的收据不虚构该指标。
  if 'integrated_lufs' in record:assert math.isfinite(record['integrated_lufs']),path
  assert record['true_peak_dbfs']<=-1.8,path
  assert 20*math.log10(float(np.max(np.abs(data.astype(np.int32))))/32768)<=-1.8,path
  assert record['source_kind'] in ['original','episode','derivative'] and record['license']
  metrics.append({'id':record['id'],'seconds':seconds,'channels':channels,'integrated_lufs':record.get('integrated_lufs'),'sha256':record['sha256']})
 effects=read(ROOT/'content/presentation/phase3_projectiles.json');fx=[]
 atlases=check_atlases(effects)
 for key in ['beam_loop','zetton_super_fire']:
  for level,clip in effects[key]['variants'].items():
   path=ROOT/clip['texture'].removeprefix('res://');im=Image.open(path).convert('RGBA')
   assert clip['display_scale']==[1,1]
   assert set(im.getchannel('A').tobytes())<={0,255}
   heights=[]
   for i,r in enumerate(clip['rects']):
    x,y,w,h=r;frame=np.array(im.crop((x,y,x+w,y+h)))
    if key=='beam_loop':
     assert np.array_equal(frame[:,0],frame[:,-1]),'平铺边界不一致'
     assert np.all(frame[h//2,:,3]==255),'中心存在透明断点'
    bounds=Image.fromarray(frame).getbbox();heights.append(bounds[3]-bounds[1])
    if key=='zetton_super_fire':
     box=clip['frame_boxes'][i];assert box[2:]==[bounds[2]-bounds[0],bounds[3]-bounds[1]]
   if key=='zetton_super_fire' and level=='3':assert all(249<=h<=332 for h in heights)
   fx.append({'effect':key,'level':int(level),'native_alpha_heights':heights,'runtime_scale':[1,1]})
 out={'audio':metrics,'effects':fx,'atlases':atlases,'note':'资源尺寸/Alpha/哈希/平铺边界核对，不代替实际画面与听感验收'}
 output.parent.mkdir(parents=True,exist_ok=True)
 output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('FX_AUDIO_RESOURCES PASS')
if __name__=='__main__':main()
