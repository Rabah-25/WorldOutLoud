package org.worldoutloud.phone;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.widget.*;
import java.util.*;

/** Android host for the existing same-origin WebRTC publisher. No JavaScript bridge. */
public final class PublisherActivity extends Activity {
    private WebView web;
    private String origin;
    private PermissionRequest pending;
    private boolean french() { return Locale.getDefault().getLanguage().equals("fr"); }
    private String tr(String en,String fr) { return french()?fr:en; }
    @Override public void onCreate(Bundle state) { super.onCreate(state); choose(); }
    private void choose() {
        LinearLayout form=new LinearLayout(this); form.setOrientation(LinearLayout.VERTICAL);
        EditText address=new EditText(this); address.setSingleLine(); address.setHint(tr("Trusted demo HTTPS address","Adresse HTTPS de la démo"));
        Button open=new Button(this); open.setText(tr("Open WorldOutLoud","Ouvrir WorldOutLoud")); form.addView(address);form.addView(open);setContentView(form);
        open.setOnClickListener(new android.view.View.OnClickListener(){public void onClick(android.view.View v){Uri u=Uri.parse(address.getText().toString().trim());
            if(!"https".equals(u.getScheme()) || u.getHost()==null || u.getUserInfo()!=null || u.getQuery()!=null || u.getFragment()!=null || !("".equals(u.getPath()) || "/".equals(u.getPath()))) {address.setError(tr("Enter a trusted HTTPS origin","Saisissez une origine HTTPS de confiance"));return;}
            origin="https://"+u.getEncodedAuthority(); show();}});
    }
    private boolean sameOrigin(Uri u) { return u!=null && "https".equals(u.getScheme()) && origin.equals("https://"+u.getEncodedAuthority()); }
    private void show() {
        web=new WebView(this);setContentView(web);WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setCacheMode(WebSettings.LOAD_NO_CACHE);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return !sameOrigin(r.getUrl());}});
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onPermissionRequest(PermissionRequest r){
                if(!sameOrigin(r.getOrigin()) || pending!=null){r.deny();return;}
                ArrayList<String> missing=new ArrayList<>();
                for(String res:r.getResources()){String p=permission(res);if(p==null){r.deny();return;}if(checkSelfPermission(p)!=PackageManager.PERMISSION_GRANTED)missing.add(p);}
                pending=r;if(missing.isEmpty())finishPermission();else requestPermissions(missing.toArray(new String[0]),1);
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest r){if(r==pending)pending=null;}
        });web.loadUrl(origin+"/");
    }
    private String permission(String resource){if(PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(resource))return Manifest.permission.CAMERA;if(PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resource))return Manifest.permission.RECORD_AUDIO;return null;}
    private void finishPermission(){PermissionRequest r=pending;pending=null;if(r==null)return;for(String resource:r.getResources()){String p=permission(resource);if(p==null || checkSelfPermission(p)!=PackageManager.PERMISSION_GRANTED){r.deny();return;}}r.grant(r.getResources());}
    @Override public void onRequestPermissionsResult(int id,String[] names,int[] results){super.onRequestPermissionsResult(id,names,results);if(id==1)finishPermission();}
    @Override protected void onStop(){super.onStop();if(web!=null){if(pending!=null){pending.deny();pending=null;}WebView old=web;web=null;choose();old.stopLoading();old.destroy();}}
}
