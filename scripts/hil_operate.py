"""Bounded USB-only automated real Quest session; account grants stay in RAM."""
import argparse,hashlib,json,os,re,socket,subprocess,time
from pathlib import Path
from datetime import datetime,timezone
import httpx
from dotenv import dotenv_values
from scripts.hil_auth_probe import issuer_host
from scripts.build_quest_release import validate_package
ROOT=Path(__file__).resolve().parents[1]
SDK=Path('C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK')
SERIAL='340YC20G7L00MF';PACKAGE='org.worldoutloud.quest'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--images-consented',action='store_true');parser.add_argument('--single',action='store_true');parser.add_argument('--video-only',action='store_true');args=parser.parse_args()
    os.chdir(ROOT);(ROOT/'quest/STOCK_DEVICE_POLICY.md').read_text()
    folder=ROOT/'tmp'/('hil-operation-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S'));folder.mkdir()
    report={'utc':datetime.now(timezone.utc).isoformat(),'serial':SERIAL,'images_shared':False,'image_sharing_consented':args.images_consented,'operations':[]};port=None;capability=None;grant=None;samples=[];starts=0;original_config=None
    def run(cmd):
        r=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=40)
        if r.returncode:raise RuntimeError('COMMAND_FAILED_'+Path(str(cmd[0])).name)
        return r.stdout
    def adb(*cmd):return run([SDK/'platform-tools/adb.exe','-s',SERIAL,*cmd])
    def command(action):
        nonlocal starts
        payload={'capability':capability,'action':action}
        if action=='start':
            payload.update(url=endpoint['https_url'],grant=grant,allow_images=args.images_consented and starts==0);starts+=1
        with socket.create_connection(('127.0.0.1',port),timeout=5) as client:
            client.sendall((json.dumps(payload)+'\n').encode());client.recv(1024)
        payload.clear();report['operations'].append(action)
    try:
        if adb('get-state').strip()!='device' or adb('shell','getprop','ro.product.model').strip()!='Quest 3S':raise RuntimeError('VERIFIED_QUEST_REQUIRED')
        receipt=json.loads((ROOT/'evidence/test-results/hil-quest-apk.json').read_text());apk=ROOT/receipt['apk']
        if hashlib.sha256(apk.read_bytes()).hexdigest()!=receipt['sha256']:raise RuntimeError('APK_HASH_MISMATCH')
        bt=SDK/'build-tools/36.0.0';os.environ['JAVA_HOME']=str(SDK.parent/'OpenJDK')
        validate_package(run([bt/'aapt.exe','dump','badging',apk]))
        installed=next(x[8:] for x in adb('shell','pm','path',PACKAGE).splitlines() if x.endswith('/base.apk'));adb('pull',installed,str(folder/'previous.apk'))
        def signer(p):return re.search(r'certificate SHA-256 digest: ([0-9a-f]+)',run([bt/'apksigner.bat','verify','--print-certs',p])).group(1)
        if signer(apk)!=signer(folder/'previous.apk') or signer(apk)!=receipt['certificate_sha256']:raise RuntimeError('SIGNER_MISMATCH')
        def permissions(p):return set(re.findall(r"uses-permission: name='([^']+)'",run([bt/'aapt.exe','dump','permissions',p])))
        if permissions(apk)!=permissions(folder/'previous.apk'):raise RuntimeError('CHANGED_PERMISSIONS_REVIEW_REQUIRED')
        changed=hashlib.sha256((folder/'previous.apk').read_bytes()).hexdigest()!=receipt['sha256']
        if changed:
            if 'Success' not in adb('install','-r',str(apk)):raise RuntimeError('INSTALL_FAILED')
        installed=next(x[8:] for x in adb('shell','pm','path',PACKAGE).splitlines() if x.endswith('/base.apk'))
        adb('pull',installed,str(folder/'installed.apk'))
        if hashlib.sha256((folder/'installed.apk').read_bytes()).hexdigest()!=receipt['sha256']:raise RuntimeError('INSTALLED_HASH_MISMATCH')
        report.update(apk_sha256=receipt['sha256'],installed='PASS normal install-r; no data clear' if changed else 'PASS already installed exact verified revision; no reinstall')
        previous_capability=None
        try:
            adb('pull','/sdcard/Android/data/'+PACKAGE+'/files/hil-capability.txt',str(folder/'previous-capability-private.txt'))
            previous_capability=(folder/'previous-capability-private.txt').read_text().strip()
        except RuntimeError:pass
        if args.video_only:
            remote='/sdcard/Android/data/'+PACKAGE+'/files/session.json'
            adb('pull',remote,str(folder/'owner-session-private.json'));original_config=json.loads((folder/'owner-session-private.json').read_text(encoding='utf-8-sig'))
            video_config={**original_config,'enable_live_voice':False,'allow_cloud_images':False};(folder/'video-session-private.json').write_text(json.dumps(video_config))
            adb('shell','am','force-stop',PACKAGE);adb('push',str(folder/'video-session-private.json'),remote)
        adb('shell','am','start','-n',PACKAGE+'/com.unity3d.player.UnityPlayerGameActivity')
        for _ in range(90):
            try:
                adb('pull','/sdcard/Android/data/'+PACKAGE+'/files/hil-capability.txt',str(folder/'capability-private.txt'));capability=(folder/'capability-private.txt').read_text().strip()
                if not args.video_only or capability!=previous_capability:break
                capability=None;time.sleep(1)
            except RuntimeError:time.sleep(1)
        if not capability:raise RuntimeError('HIL_BOOTSTRAP_UNAVAILABLE')
        port=int(adb('forward','tcp:0','tcp:39991').strip())
        endpoint=json.loads((ROOT/'tmp/live-endpoint.json').read_text());config=dotenv_values(ROOT/'.env');creds=dotenv_values(ROOT/'.env.hardware-test')
        with httpx.Client(timeout=20,trust_env=False) as client:
            cfg=client.get(endpoint['https_url']+'/api/config');cfg.raise_for_status()
            if cfg.json().get('backend_instance')!=endpoint['backend_instance']:raise RuntimeError('BACKEND_INSTANCE_MISMATCH')
            response=client.post(endpoint['https_url']+'/api/auth/login',json={'email':creds['WOL_HIL_EMAIL'],'password':creds['WOL_HIL_PASSWORD']});creds.clear();response.raise_for_status();grant=response.json()
            if issuer_host(grant['access_token'])!=config['SUPABASE_URL'].split('/')[2]:raise RuntimeError('JWT_PROJECT_MISMATCH')
            command('start')
            for index in range(25 if args.single else 50):
                time.sleep(2)
                try:
                    adb('pull','/sdcard/Android/data/'+PACKAGE+'/files/diagnostics.json',str(folder/'device-private.json'));d=json.loads((folder/'device-private.json').read_text())
                    keys=('timestamp','active','camera_ready','camera_fps','copied_frames','completed_inferences','inference_ms','objects','valid_depths','nearest_depth_m','microphone_peak','speaker_samples_consumed','speaker_playing','stream_status')
                    row={k:d.get(k) for k in keys};status=client.get(endpoint['https_url']+'/api/status',headers={'Authorization':'Bearer '+grant['access_token']});status.raise_for_status();state=status.json()
                    row['pipeline']=state.get('pipeline');row['publisher_state']=state.get('publisher_state');row['rtc']=state.get('rtc');samples.append(row)
                    if not args.single and index in (30,40):
                        command('stop');time.sleep(2)
                        # Logout invalidates refresh tokens; obtain a new normal grant for each restart.
                        credentials=dotenv_values(ROOT/'.env.hardware-test')
                        refreshed=client.post(endpoint['https_url']+'/api/auth/login',json={'email':credentials['WOL_HIL_EMAIL'],'password':credentials['WOL_HIL_PASSWORD']});credentials.clear();refreshed.raise_for_status();grant.clear();grant=refreshed.json()
                        command('start')
                except (httpx.HTTPError,RuntimeError):report['sampling_error']='DEVICE_OR_API_REQUEST_FAILED';break
            command('stop')
        report['samples']=samples;report['images_shared']=args.images_consented and any((r.get('pipeline') or {}).get('voice',{}).get('images_sent',0)>0 for r in samples);report['status']='MEASURED; acceptance depends on actual counters, labels and witnessed audio'
    except Exception as e:report.update(status='BLOCKED',error=str(e) if isinstance(e,RuntimeError) else type(e).__name__)
    finally:
        if port is not None:
            try:command('stop')
            except Exception:report['cleanup_error']='USB_CONTROL_UNAVAILABLE'
            try:adb('forward','--remove','tcp:'+str(port))
            except Exception:report['forward_cleanup_error']='OWNED_FORWARD_REMOVE_FAILED'
        if original_config is not None:
            original_config['allow_cloud_images']=False
            if 'endpoint' in locals():original_config['server_url']=endpoint['https_url']
            (folder/'restore-session-private.json').write_text(json.dumps(original_config))
            try:adb('push',str(folder/'restore-session-private.json'),'/sdcard/Android/data/'+PACKAGE+'/files/session.json')
            except Exception:report['config_restore_error']='APP_FILE_TRANSFER_FAILED'
        if grant:grant.clear()
        (folder/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('Private physical report:',folder/'report.json');print('Status:',report.get('status'))
        if report.get('status')=='BLOCKED':raise SystemExit(2)

if __name__=='__main__':main()
