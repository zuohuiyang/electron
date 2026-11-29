"""User-corrected design: original startup source plus one retained design."""
import datetime, difflib, hashlib, json, pathlib, subprocess
R=pathlib.Path(__file__).parent;S=pathlib.Path('C:/electron/startup-50-isolated/src')
D=R/'single-gain-validation-20261005'; T=D/'original-plus-one'
assert not T.exists();T.mkdir()
def sha(b):return hashlib.sha256(b).hexdigest()
def text(b):return b.decode('utf-8').replace('\r\n','\n')
def h31(name):
    p=D/'h31-source'/name
    return text(p.read_bytes()) if p.exists() else text((S/name).read_bytes())
def original(name,revision='HEAD'):
    repo='.';rel=name
    for prefix in ['electron/','third_party/electron_node/','v8/']:
        if name.startswith(prefix):repo=prefix.rstrip('/');rel=name[len(prefix):];break
    return text(subprocess.check_output(['git','show',revision+':'+rel],cwd=S/repo))
def replace(s,a,b,n=1):assert s.count(a)==n,(a,s.count(a));return s.replace(a,b)
base={}
names=set()
for entry in json.loads((D/'design-index.json').read_text(encoding='utf-8')):
    manifest=json.loads((D/'designs'/entry['variant']/'source-manifest.json').read_text(encoding='utf-8'))
    names.update(manifest['source'])
names.update(['ui/display/win/uwp_text_scale_factor.h','ui/gfx/win/direct_write.cc','ui/gfx/win/direct_write.h','content/browser/renderer_host/input/stylus_handwriting_controller_win.cc','ui/base/ime/win/input_method_win_tsf.cc','ui/base/ime/win/tsf_bridge.cc','ui/base/ime/win/tsf_bridge.h'])
for name in names:base[name]=original(name,'b64a588ab2' if name in ['electron/default_app/main.ts','electron/shell/app/electron_loader_win.cc'] else 'HEAD')
# Keep the separate, already validated GPU disconnect repair common to rebuilt
# control and every native candidate. It is not one of the 19 designs.
common=['gpu/ipc/client/command_buffer_proxy_impl.cc']
designs={}
f='electron/default_app/main.ts';designs[1]={f:original(f,'8812cdf3e7')}
designs[2]={'net/base/network_interfaces_win.cc':h31('net/base/network_interfaces_win.cc')}
designs[3]={'ui/native_theme/native_theme_win.cc':h31('ui/native_theme/native_theme_win.cc')}
designs[4]={'third_party/electron_node/deps/uv/src/win/util.c':h31('third_party/electron_node/deps/uv/src/win/util.c')}
designs[5]={f:h31(f) for f in ['third_party/electron_node/deps/uv/src/win/'+n for n in ['internal.h','tcp.c','winsock.c']]}
designs[6]={f:h31(f) for f in ['ui/display/win/uwp_text_scale_factor.cc','ui/display/win/uwp_text_scale_factor.h']}
designs[7]={'third_party/electron_node/tools/js2c.cc':h31('third_party/electron_node/tools/js2c.cc')}
designs[8]={f:replace(base[f],"import * as util from 'util';","import util = require('util');") for f in ['electron/lib/common/init.ts','electron/lib/node/asar-fs-wrapper.ts']}
designs[9]={'third_party/electron_node/lib/internal/fs/promises.js':h31('third_party/electron_node/lib/internal/fs/promises.js')}
f='electron/lib/node/asar-fs-wrapper.ts'
designs[10]={f:replace(h31(f),"import util = require('util');","import * as util from 'util';"),'electron/lib/node/init.ts':h31('electron/lib/node/init.ts')}
f='electron/default_app/main.ts';s=base[f]
s=replace(s,"import * as fs from 'node:fs';","const fs = Module.createRequire(import.meta.url)('node:fs') as typeof import('node:fs');")
s=replace(s,'const { app, dialog } = electron;','const { app } = electron;')
s=replace(s,"dialog.showErrorBox('Error launching app', message);","electron.dialog.showErrorBox('Error launching app', message);")
designs[11]={f:s}
f='electron/lib/browser/api/session.ts';s=h31(f)
s=replace(s,"const { fromPartition, fromPath, Session } = process._linkedBinding('electron_browser_session');","const { fromPartition, fromPath, Session } = process._linkedBinding('electron_browser_session');\nconst { isDisplayMediaSystemPickerAvailable } = process._linkedBinding('electron_browser_desktop_capturer');")
s=replace(s,"opts && opts.useSystemPicker &&\n        process._linkedBinding('electron_browser_desktop_capturer').isDisplayMediaSystemPickerAvailable()","opts && opts.useSystemPicker && isDisplayMediaSystemPickerAvailable()")
designs[12]={f:s,'electron/lib/browser/api/protocol.ts':h31('electron/lib/browser/api/protocol.ts'),'electron/lib/common/init.ts':replace(h31('electron/lib/common/init.ts'),"import util = require('util');","import * as util from 'util';")}
designs[13]={f:h31(f) for f in ['content/browser/renderer_host/input/stylus_handwriting_controller_win.cc','ui/base/ime/init/input_method_initializer.cc','ui/base/ime/win/input_method_win_tsf.cc','ui/base/ime/win/tsf_bridge.cc','ui/base/ime/win/tsf_bridge.h']}
f='electron/lib/browser/api/session.ts';s=h31(f)
s=replace(s,"  // Creating a Session does not require the JS fetch and stream adapters.\n  const { fetchWithSession } =\n    require('@electron/internal/browser/api/net-fetch') as typeof import('@electron/internal/browser/api/net-fetch');\n",'')
s="import { fetchWithSession } from '@electron/internal/browser/api/net-fetch';\n"+s
designs[16]={f:s,**{f:h31(f) for f in ['electron/lib/browser/api/web-contents.ts','electron/lib/browser/guest-view-manager.ts']}}
designs[17]={'electron/shell/app/electron_main_win.cc':h31('electron/shell/app/electron_main_win.cc')}
designs[23]={'third_party/electron_node/deps/ada/ada.cpp':h31('third_party/electron_node/deps/ada/ada.cpp')}
f='electron/shell/app/electron_loader_win.cc';s=h31(f)
start=s.index('void WarmCommonAppDataAfterPreread()');end=s.index('class RuntimePreReader',start)
x=s[:start]+s[end:];x=replace(x,'        WarmCommonAppDataAfterPreread();\n','');x=replace(x,'    WarmCommonAppDataAfterPreread();\n','');x=replace(x,'#include <shlobj.h>\n','')
designs[24]={f:x}
designs[30]={f:h31(f) for f in ['ui/gfx/win/direct_write.cc','ui/gfx/win/direct_write.h','electron/shell/app/electron_main_delegate.cc']}
f='electron/shell/app/electron_loader_win.cc';s=h31(f)
helper=s[s.index('void WarmCommonAppDataAfterPreread()'):s.index('class RuntimePreReader')]
x=replace(base[f],'#include <windows.h>  // windows.h must be included first','#include <windows.h>  // windows.h must be included first\n#include <shlobj.h>')
x=replace(x,'class RuntimePreReader',helper+'class RuntimePreReader')
x=replace(x,'    delete this;','    WarmCommonAppDataAfterPreread();\n    delete this;')
designs[31]={f:x}
def save(name,s,dest):
    p=dest/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
    # Store normalized LF source and record the actual bytes to be applied.
    b=s.encode('utf-8');p.write_bytes(b);return sha(b)
baseline_hashes={name:save(name,s,T/'base') for name,s in base.items()}
common_hashes={name:sha((S/name).read_bytes()) for name in common}
entries=[]
for number,files in designs.items():
    variant='s19-h'+str(number);dest=T/variant;dest.mkdir()
    records={};diff=''
    for name,s in files.items():
        assert name in base and base[name]!=s,name
        records[name]={'baselineSha256':baseline_hashes[name],'candidateSha256':save(name,s,dest)}
        diff+=''.join(difflib.unified_diff(base[name].splitlines(True),s.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
    (dest/'single.patch').write_text(diff,encoding='utf-8')
    (dest/'source-manifest.json').write_text(json.dumps({'id':'H'+str(number),'variant':variant,'source':records,'patchSha256':sha(diff.encode()),'comparison':'original baseline + only this design'},indent=2),encoding='utf-8')
    entries.append({'id':'H'+str(number),'variant':variant,'sourceFiles':list(records),'stage':'prepared','archiveMode':'original-runtime-asar-only' if number in [1,11] else 'matched-rebuild'})
(T/'base/source-manifest.json').write_text(json.dumps({'source':baseline_hashes,'commonValidationRepair':common_hashes,'originalElectronBase':'b64a588ab2b704da17e282f7d399ebd146be35da','historicOriginalMainSha256':'c46195d2752e6aa0eb05364f86de2403a4e04d57040d4ee186709b35cf671a78','interpretation':'Native candidates compare against a matched rebuild of original startup source. Historic original byte comparison is a separate validation; relink/cache byte differences must not be credited to a design.'},indent=2),encoding='utf-8')
(T/'design-index.json').write_text(json.dumps(entries,indent=2),encoding='utf-8')
p=D/'state.json';state=json.loads(p.read_text(encoding='utf-8'))
state.update(design='Original baseline + only one design versus original baseline',correctedByUserUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),supersededPreparation='designs/a19-off-h*: prepared only; never built or scored',designs=entries)
p.write_text(json.dumps(state,indent=2),encoding='utf-8')
print(json.dumps({'preparedSingleDesigns':len(entries),'baselineProductionFiles':len(base),'commonValidationRepair':common_hashes}))
