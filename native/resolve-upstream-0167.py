from pathlib import Path
import json
import re
import subprocess
import sys

root = Path(sys.argv[1])
def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True)
def exact(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Expected one occurrence: ' + old[:150])
    return text.replace(old, new, 1)
def read(name):
    return (root / name).read_text()
def write(name, text):
    (root / name).write_text(text)
def stamp(name, version, dependency=None):
    data = json.loads(git('show', ':2:' + name))
    data['version'] = version
    if dependency:
        data.setdefault('requires', {}).update(dependency)
    if name.startswith('native/'):
        data['uninstallable'] = True
    write(name, json.dumps(data, indent=2) + '\n')

cr = 'native/cluster-render/'
woc = 'native/waze-on-cluster/'
app = 'apps/robertn_waze_cluster/'
versions = {
    app + 'mgu-app.json': ('0.7.3', {'waze-on-cluster': '2.9.11'}),
    app + 'package/package.json': ('0.7.3', None),
    cr + 'component.json': ('2.9.12', None),
    woc + 'component.json': ('2.9.11', {'cluster-render': '2.9.12'}),
}
conflicts = set(git('diff', '--name-only', '--diff-filter=U').splitlines())
expected = set(versions) | {cr + 'src/compositor.cpp', cr + 'src/video_layer.cpp', cr + 'src/video_layer.h',
    woc + 'Makefile', woc + 'src/keys.cpp', woc + 'src/main.cpp', woc + 'waze-on-cluster.conf'}
if conflicts != expected:
    raise ValueError('Unexpected conflict set: ' + str(sorted(conflicts ^ expected)))
for name, (version, dependency) in versions.items():
    stamp(name, version, dependency)

pattern = re.compile(r'^<<<<<<< HEAD\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n', re.M | re.S)
def resolve(name, handlers):
    text = read(name)
    found = list(pattern.finditer(text))
    if len(found) != len(handlers):
        raise ValueError('Unexpected conflict count: ' + name)
    for m, f in reversed(list(zip(found, handlers))):
        text = text[:m.start()] + f(m[1], m[2]) + text[m.end():]
    write(name, text)
def both(a, b):
    return a + b
def block(a, b):
    if 'map_' not in a and 'dictionary_' not in a:
        raise ValueError('Missing upstream block dictionary handling')
    return exact(b, 'g->uniform(block_quad_, "u_size", size, 2)', '(!(dictionary_ || masked) || g->uniform(block_quad_, "u_indexed", &zero, 1)) &&\n              g->uniform(block_quad_, "u_size", size, 2)')
def compositor(a, b):
    if 'video->dictionary()' not in a:
        raise ValueError('Missing indexed edge support')
    return exact(b, 'if (static_cast<VideoLayer *>(e.layer.get())->set_edge(ed, edge_fx_[0], edge_fx_[1], mask_fx_[0], mask_fx_[1])) {',
        'auto *video = static_cast<VideoLayer *>(e.layer.get());\n                if (video->set_edge(ed, edge_fx_[0], edge_fx_[video->dictionary() ? 2 : 1], mask_fx_[0], mask_fx_[1])) {')
resolve(cr + 'src/compositor.cpp', [compositor])
resolve(cr + 'src/video_layer.cpp', [block])
resolve(cr + 'src/video_layer.h', [lambda a,b: a + '\n'.join(l for l in b.splitlines() if 'kMask' in l) + '\n'])
# The new dictionary path only applies to the upstream 1088x480 format. Use its exact lookup in the masked block shader as well.
name = cr + 'src/video_layer.cpp'
s = read(name)
lookup = re.search(r'const char \*const kMapLookup = R"\((.*?)\)";', read(cr + 'kit/block_pack.cpp'), re.S).group(1)
start = s.index('const char *const kMaskBlockFragmentShader')
end = s.index('})";', start) + len('})";')
shader = s[start:end]
shader = exact(shader, 'void main() {', lookup + '\nvoid main() {')
shader = exact(shader, 'vec2 q = p - blk * 4.0;', 'vec2 q = p - blk * 4.0;\n    blk = map_block(blk);')
s = s[:start] + shader + s[end:]
s = exact(s, 'if (block_quad_ && block_bank_)\n                    g_->texture(block_quad_, "u_image", block_buf_[block_bank_]);',
          'if (block_quad_)\n                    bank_quads(block_buf_[block_bank_]);')
write(name, s)

def make_sources(a,b):
    return exact(a, 'src/guidance_link.cpp', 'src/guidance_link.cpp src/waze_nav_vision.cpp')
def make_tests(a,b):
    return exact(a, '$(BUILD)/host/guidance_hook_test', '$(BUILD)/host/guidance_hook_test $(BUILD)/host/waze_nav_vision_test')
resolve(woc + 'Makefile', [make_sources, make_tests, lambda a,b: a+'\n'+b])
resolve(woc + 'src/keys.cpp', [both])
resolve(woc + 'src/main.cpp', [lambda a,b: exact(a, '{"map_updates", 0, 1}', '{"map_updates", 0, 1}, {"waze_nav", 0, 1}, {"waze_nav_fps", 0, 10}')])
resolve(woc + 'waze-on-cluster.conf', [lambda a,b: exact(a, 'pan_blocks = 1', 'pan_blocks = 0')])
for name in expected:
    if re.search(r'^<<<<<<< |^=======|^>>>>>>> ', read(name), re.M):
        raise ValueError('Unresolved markers: ' + name)
    git('add', name)
