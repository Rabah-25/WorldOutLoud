"""Bounded real password grants; only sanitized outcomes/issuer hostnames leave RAM."""
import argparse,base64,json,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime,timezone
import httpx
from dotenv import dotenv_values
ROOT=Path(__file__).resolve().parents[1]

def issuer_host(token):
    payload=token.split('.')[1];data=json.loads(base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)))
    return urlsplit(data.get('iss','')).hostname

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--origin');args=parser.parse_args()
    private=ROOT/'.env.hardware-test'
    if subprocess.run(['git','check-ignore','--quiet',str(private)],cwd=ROOT).returncode:raise SystemExit('Credential file must be Git-ignored')
    credentials=dotenv_values(private);body={'email':credentials.get('WOL_HIL_EMAIL') or '', 'password':credentials.get('WOL_HIL_PASSWORD') or ''}
    if not all(body.values()):raise SystemExit('BLOCKED: populate local ignored credentials; never send them in chat')
    config=dotenv_values(ROOT/'.env');project=urlsplit(config['SUPABASE_URL']).hostname
    report={'utc':datetime.now(timezone.utc).isoformat(),'project_host':project,'linked_project_ref':(ROOT/'supabase/.temp/project-ref').read_text().strip(),'tests':{},'production_mutations':'password grants only; no users or stored records changed'}
    origin=args.origin or json.loads((ROOT/'tmp/live-endpoint.json').read_text())['https_url']
    sources=[('permanent_dashboard','https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev/api/auth/login',{}),('live_backend',origin+'/api/auth/login',{}),('direct_local_project',config['SUPABASE_URL']+'/auth/v1/token?grant_type=password',{'apikey':config['SUPABASE_PUBLISHABLE_KEY']})]
    try:
        with httpx.Client(timeout=20,trust_env=False,follow_redirects=False) as client:
            for name,url,headers in sources:
                response=client.post(url,json=body,headers=headers);result={'http':response.status_code}
                data=response.json()
                if response.is_success and isinstance(data.get('access_token'),str):
                    result['jwt_issuer_host']=issuer_host(data['access_token'])
                    if result['jwt_issuer_host']==project:
                        checked=client.get(config['SUPABASE_URL']+'/auth/v1/user',headers={'apikey':config['SUPABASE_PUBLISHABLE_KEY'],'Authorization':'Bearer '+data['access_token']})
                        result['local_project_token_verified']=checked.status_code==200
                        if checked.status_code==200:
                            logout=client.post(config['SUPABASE_URL']+'/auth/v1/logout',params={'scope':'local'},headers={'apikey':config['SUPABASE_PUBLISHABLE_KEY'],'Authorization':'Bearer '+data['access_token']})
                            result['own_test_session_logout_http']=logout.status_code
                    result['status']='AUTOMATED PASS normal real login'
                else:
                    # Fixed enum only. Never save provider error text, credentials or tokens.
                    code=data.get('error_code') or data.get('code') or data.get('detail')
                    allowed={'invalid_credentials','email_not_confirmed','over_request_rate_limit','AUTH_CREDENTIALS_REJECTED','SUPABASE_AUTH_UNAVAILABLE','SUPABASE_RATE_LIMIT','AUTH_PROVIDER_UNAVAILABLE'}
                    result.update(status='FAILED',provider_code=code if code in allowed else 'UNCLASSIFIED_PROVIDER_ERROR')
                report['tests'][name]=result;data.clear();response.close();print(name,json.dumps(result))
    finally:
        body.clear();credentials.clear()
    (ROOT/'evidence/test-results/hil-auth-comparison.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
