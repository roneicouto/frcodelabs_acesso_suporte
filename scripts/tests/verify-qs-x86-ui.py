"""Exercise the actual QS HTML with an offline backend and the pinned x86 renderer.

Pass --host pointing to a Windows x86 executable built from sciter-ui-host.rs
with the sciter-rs revision in config/windows-x86.json; --dll is that config's
pinned Sciter DLL. No server, receiving password or real updater is used.
"""
import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MOCK = '''
var applyCalls=0;
var testPhase="ready";
var startup={start_with_windows:true,start_minimized:true,windows_startup:__WINDOWS_STARTUP__,tray_active:false,installed:false,service_running:false,installing:false,error:""};
var trayCalls=0;
var installCalls=0;
function scaleIt(n){return n;}
function centerize(w,h){view.move(100,100,w,h);}
var handler={get_id:function(){return "123456789";},temporary_password:function(){return "test1234";},
get_connect_status:function(){return [1];},cf_qs_check:function(){},
closing:function(x,y,w,h){stdout.println("CLOSED applyCalls="+applyCalls);},
cf_qs_status:function(){return JSON.stringify({phase:testPhase,detail:"Download verificado. Pronto para atualizar.",busy:false});},
cf_qs_apply:function(){++applyCalls;stdout.println("APPLY CALLED");return true;},
cf_qs_startup_init:function(){return JSON.stringify(startup);},
cf_qs_startup_status:function(){return JSON.stringify(startup);},
cf_qs_startup_hide:function(){++trayCalls;startup.tray_active=true;view.windowState=View.WINDOW_HIDDEN;return JSON.stringify(startup);},
cf_qs_startup_set:function(json){var values=JSON.parse(json);if(values.install){++installCalls;startup.install_error="Fixture: autorização cancelada";}else{for(var key in values)startup[key]=values[key];}return JSON.stringify(startup);}};
'''
TEST = '''
var step=0;
self.timer(50ms,function(){view.windowState=View.WINDOW_SHOWN;return false;});
self.timer(1200ms,function(){
 ++step;
 if(step==1){stdout.println("HIDDEN="+(view.windowState==View.WINDOW_HIDDEN));return true;}
 if(step==2){stdout.println("STILL_HIDDEN="+(view.windowState==View.WINDOW_HIDDEN)+" TRAY_CALLS="+trayCalls);view.windowState=View.WINDOW_SHOWN;return true;}
 var (x,y,w,h)=view.box(#rectw,#border,#screen);
 var (a,b,cw,ch)=view.box(#rectw,#client,#screen);
 stdout.println("GEOMETRY step="+step+" outer="+w+"x"+h+" client="+cw+"x"+ch+" main="+$(#main).box(#height,#border));
 if(step==3){
   stdout.println("DEFAULTS="+$(#start-windows).value+","+$(#start-minimized).value);
   $(#start-windows).value=false;$(#start-windows).sendEvent(Event.BUTTON_STATE_CHANGED);
   $(#start-minimized).value=false;$(#start-minimized).sendEvent(Event.BUTTON_STATE_CHANGED);
   stdout.println("SAVED="+startup.start_with_windows+","+startup.start_minimized);
   $(#apply).sendEvent("click");stdout.println("CONFIRM="+confirming);
 }
 if(step==4){$(#cancel-update).sendEvent("click");stdout.println("CANCEL="+confirming+" applyCalls="+applyCalls);}
 if(step==6){$(#apply).sendEvent("click");$(#confirm-update).sendEvent("click");return false;}
 return true;
});
'''


INSTALLED_TEST = '''
var step=0;
self.timer(50ms,function(){view.windowState=View.WINDOW_SHOWN;return false;});
self.timer(800ms,function(){
 ++step;
 if(step==1){
   stdout.println("INSTALLED_VISIBLE="+(view.windowState==View.WINDOW_SHOWN));
   stdout.println("PORTABLE="+$(#portable-options).style#display+" INSTALL="+$(#install).style#display);
   stdout.println("SERVICE="+$(#service-state).text);
   startup.service_running=false;refresh();
   stdout.println("REPAIR="+$(#install).text);
   $(#install).sendEvent("click");$(#cancel-install).sendEvent("click");
   stdout.println("CANCEL_INSTALL="+installCalls);
   $(#install).sendEvent("click");$(#confirm-install).sendEvent("click");
   stdout.println("INSTALL_CALLS="+installCalls+" ERROR="+$(#install-error).text);
   return true;
 }
 view.close();return false;
});
'''


def verify(args, windows_startup, installed=False):
    html = (ROOT/'scripts/windows-x86/index.html').read_text(encoding='utf-8')
    mock = MOCK.replace('__WINDOWS_STARTUP__', 'true' if windows_startup else 'false')
    if installed:
        mock = mock.replace('installed:false,service_running:false', 'installed:true,service_running:true')
    html = html.replace('include "common.tis";', mock).replace('</script>', (INSTALLED_TEST if installed else TEST)+'\n</script>')
    for name, value in [('LOGO', ''), ('PRODUCT', 'Offline fixture'), ('COMPANY', 'Test'),
                        ('VERSION', 'test'), ('BASE', 'test'), ('NOTICE', 'Test notice'), ('LICENSE', 'Test license')]:
        html = html.replace('__'+name+'__', value)
    with tempfile.TemporaryDirectory(prefix='cf-qs-ui-') as folder:
        path = Path(folder)/'index.html'
        path.write_text(html, encoding='utf-8')
        (path.parent/'common.css').write_bytes((ROOT/'upstream/src/ui/common.css').read_bytes())
        env = dict(os.environ, CF_SCITER_DLL=str(args.dll.resolve()))
        result = subprocess.run([str(args.host.resolve()), 'file://'+path.as_posix()], env=env,
                                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=15)
    output = result.stdout+'\n'+result.stderr
    assert result.returncode == 0 and 'ERROR:TIS' not in output, output
    if installed:
        assert 'INSTALLED_VISIBLE=true' in output, output
        assert 'PORTABLE=none INSTALL=none' in output, output
        assert 'SERVICE=QS instalado · Serviço ativo' in output, output
        assert 'REPAIR=Iniciar / reparar serviço' in output, output
        assert 'CANCEL_INSTALL=0' in output and 'INSTALL_CALLS=1 ERROR=Fixture:' in output, output
        assert 'CLOSED applyCalls=0' in output, output
        print('PASS: Installed QS shows service status, hides portable preferences, requires explicit repair confirmation and reports cancellation.')
        return
    hidden = 'true' if windows_startup else 'false'
    assert f'HIDDEN={hidden}' in output and f'STILL_HIDDEN={hidden} TRAY_CALLS={int(windows_startup)}' in output, output
    assert 'DEFAULTS=true,true' in output and 'SAVED=false,false' in output, output
    assert 'CONFIRM=true' in output and 'CANCEL=false applyCalls=0' in output, output
    assert output.count('APPLY CALLED') == 1 and 'CLOSED applyCalls=1' in output, output
    rows = re.findall(r'GEOMETRY step=(\d+) outer=(\d+)x(\d+) client=(\d+)x(\d+) main=(\d+)', output)
    assert len(rows) == 4, output
    for _, _, _, _, client_height, main_height in rows:
        assert int(main_height)+36 <= int(client_height), output
    assert rows[2][2] == rows[3][2], 'Window grows on each refresh: '+output
    print('PASS: '+('Windows login hides only to tray' if windows_startup else 'Manual launch stays visible despite minimized preference')+'; preferences, sizing and updater retained.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', type=Path, required=True)
    parser.add_argument('--dll', type=Path, required=True)
    args = parser.parse_args()
    for windows_startup in (False, True):
        verify(args, windows_startup)
    verify(args, True, installed=True)


if __name__ == '__main__':
    main()
