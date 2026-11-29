import difflib, hashlib, json, pathlib, subprocess
R=pathlib.Path(__file__).parent
S=pathlib.Path('C:/electron/startup-50-isolated/src')
D=R/'single-gain-validation-20261005'
hashes=json.loads((D/'h31-source-hashes.json').read_text(encoding='utf-8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):
    p=S/name;b=p.read_bytes()
    if name in hashes:assert sha(b)==hashes[name],name
    return b.decode('utf-8').replace('\r\n','\n')
def head(name):
    repo='.';rel=name
    for prefix in ['electron/','third_party/electron_node/','v8/']:
        if name.startswith(prefix):repo=prefix.rstrip('/');rel=name[len(prefix):];break
    return subprocess.check_output(['git','show','HEAD:'+rel],cwd=S/repo).decode('utf-8').replace('\r\n','\n')
def replace(s,old,new,n=1):
    assert s.count(old)==n,(old,s.count(old),n)
    return s.replace(old,new)
designs={}
f='electron/default_app/main.ts';s=read(f)
x=replace(s,"const electron = require('electron/main') as typeof import('electron/main');\n",'')
x="import * as electron from 'electron/main';\n"+x
designs[1]={f:x}
designs[2]={'net/base/network_interfaces_win.cc':head('net/base/network_interfaces_win.cc')}
f='ui/native_theme/native_theme_win.cc';s=read(f)
designs[3]={f:replace(s,'task_runner\n          ? Microsoft::WRL::Callback<AgileHandler>(on_properties_changed)\n          : Microsoft::WRL::Callback<Handler>(on_properties_changed)','Microsoft::WRL::Callback<Handler>(on_properties_changed)')}
designs[4]={'third_party/electron_node/deps/uv/src/win/util.c':head('third_party/electron_node/deps/uv/src/win/util.c')}
designs[5]={f:head(f) for f in ['third_party/electron_node/deps/uv/src/win/'+n for n in ['internal.h','tcp.c','winsock.c']]}
f='ui/display/win/uwp_text_scale_factor.cc';s=read(f)
start=s.index('    ComPtr<TextScaleChangedEventHandler> text_scale_changed_handler;')
end=s.index('    if (text_scale_changed_handler)',start)
x=s[:start]+'''    auto text_scale_changed_handler = Callback<TextScaleChangedEventHandler>(
        this, &UwpTextScaleFactorImpl::OnTextScaleFactorChanged);
'''+s[end:]
designs[6]={f:x}
designs[7]={'third_party/electron_node/tools/js2c.cc':head('third_party/electron_node/tools/js2c.cc')}
designs[8]={f:replace(read(f),"import util = require('util');","import * as util from 'util';") for f in ['electron/lib/common/init.ts','electron/lib/node/asar-fs-wrapper.ts']}
designs[9]={'third_party/electron_node/lib/internal/fs/promises.js':head('third_party/electron_node/lib/internal/fs/promises.js')}
f='electron/lib/node/asar-fs-wrapper.ts'
designs[10]={f:replace(head(f),"import * as util from 'util';","import util = require('util');"),'electron/lib/node/init.ts':head('electron/lib/node/init.ts')}
f='electron/default_app/main.ts';s=read(f)
x=replace(s,"const fs = require('node:fs') as typeof import('node:fs');\n",'')
x="import * as fs from 'node:fs';\n"+x
x=replace(x,'const { app } = electron;','const { app, dialog } = electron;')
x=replace(x,"electron.dialog.showErrorBox('Error launching app', message);","dialog.showErrorBox('Error launching app', message);")
designs[11]={f:x}
f='electron/lib/common/init.ts'
x=replace(head(f),"import * as util from 'util';","import util = require('util');")
f2='electron/lib/browser/api/session.ts';s=read(f2)
s=replace(s,"  // Creating a Session does not require the JS fetch and stream adapters.\n  const { fetchWithSession } =\n    require('@electron/internal/browser/api/net-fetch') as typeof import('@electron/internal/browser/api/net-fetch');\n",'')
s="import { fetchWithSession } from '@electron/internal/browser/api/net-fetch';\n"+s
designs[12]={f:x,f2:s,'electron/lib/browser/api/protocol.ts':head('electron/lib/browser/api/protocol.ts')}
f='ui/base/ime/init/input_method_initializer.cc'
designs[13]={f:replace(read(f),'TSFBridge::InitializeOnDemand();','TSFBridge::Initialize();')}
f='electron/lib/browser/api/session.ts';s=read(f)
s=replace(s,"const { fromPartition, fromPath, Session } = process._linkedBinding('electron_browser_session');","const { fromPartition, fromPath, Session } = process._linkedBinding('electron_browser_session');\nconst { isDisplayMediaSystemPickerAvailable } = process._linkedBinding('electron_browser_desktop_capturer');")
s=replace(s,"opts && opts.useSystemPicker &&\n        process._linkedBinding('electron_browser_desktop_capturer').isDisplayMediaSystemPickerAvailable()","opts && opts.useSystemPicker && isDisplayMediaSystemPickerAvailable()")
designs[16]={f:s,**{f:head(f) for f in ['electron/lib/browser/api/web-contents.ts','electron/lib/browser/guest-view-manager.ts']}}
designs[17]={'electron/shell/app/electron_main_win.cc':head('electron/shell/app/electron_main_win.cc')}
designs[23]={'third_party/electron_node/deps/ada/ada.cpp':head('third_party/electron_node/deps/ada/ada.cpp')}
f='electron/shell/app/electron_loader_win.cc';s=read(f)
start=s.index("    // Node's embedded snapshot")
end=s.index('    ::_WIN32_MEMORY_RANGE_ENTRY whole_image',start)
designs[24]={f:s[:start]+s[end:]}
f='electron/shell/app/electron_main_delegate.cc'
designs[30]={f:replace(read(f),'SetDeferredDirectWriteFontManagerEnabled(true)','SetDeferredDirectWriteFontManagerEnabled(false)')}
f='electron/shell/app/electron_loader_win.cc';s=read(f)
start=s.index('void WarmCommonAppDataAfterPreread()');end=s.index('class RuntimePreReader',start)
s=s[:start]+s[end:]
s=replace(s,'        WarmCommonAppDataAfterPreread();\n','')
s=replace(s,'    WarmCommonAppDataAfterPreread();\n','')
designs[31]={f:s}
entries=[]
for ident,files in designs.items():
    variant='a19-off-h'+str(ident)
    dest=D/'designs'/variant
    dest.mkdir(parents=True,exist_ok=True)
    assert not (dest/'source-manifest.json').exists(), 'Fresh preparation only'
    record={};diff=''
    for name,text in files.items():
        baseline=(S/name).read_bytes();orig=read(name)
        assert orig!=text,name
        # Preserve the exact newline style of this source file.
        b=text.replace('\n','\r\n').encode() if b'\r\n' in baseline else text.encode()
        target=dest/'source'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
        parent=D/'h31-source'/name
        if not parent.exists():parent.parent.mkdir(parents=True,exist_ok=True);parent.write_bytes(baseline)
        assert parent.read_bytes()==baseline,name
        record[name]={'h31Sha256':sha(baseline),'offSha256':sha(b)}
        diff+=''.join(difflib.unified_diff(orig.splitlines(True),text.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
    (dest/'disable.patch').write_text(diff,encoding='utf-8')
    (dest/'source-manifest.json').write_text(json.dumps({'id':'H'+str(ident),'variant':variant,'comparison':'Matched full H31 versus full H31 minus this design','source':record,'disablePatchSha256':sha(diff.encode())},indent=2),encoding='utf-8')
    entries.append({'id':'H'+str(ident),'variant':variant,'changedFiles':len(record),'patch':str(dest/'disable.patch')})
(D/'design-index.json').write_text(json.dumps(entries,indent=2),encoding='utf-8')
print(json.dumps({'prepared':len(entries),'changedFilesPerDesign':{e['id']:e['changedFiles'] for e in entries}}))
