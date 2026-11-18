package org.worldoutloud.quest;

import android.app.Activity;
import android.app.Dialog;
import android.view.Window;
import android.view.WindowManager;
import android.content.Context;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;

// A focused text field in the existing Activity. Horizon supplies the keyboard.
public final class QuestLoginEditor {
    private final Activity activity;
    private EditText field;
    private volatile String preview = "";
    private volatile String confirmed = "";
    private volatile String state = "editing";
    private Dialog dialog;

    public QuestLoginEditor(Activity activity, boolean password, boolean french) {
        this.activity = activity;
        activity.runOnUiThread(() -> open(password, french));
    }

    private void open(boolean password, boolean french) {
        if (!state.equals("editing")) return;
        dialog = new Dialog(activity);
        dialog.requestWindowFeature(Window.FEATURE_NO_TITLE);
        dialog.setOnCancelListener(ignored -> state = "cancel");
        field = new EditText(activity) {
            @Override public void onWindowFocusChanged(boolean focused) {
                super.onWindowFocusChanged(focused);
                if (focused && state.equals("editing")) {
                    requestFocus();
                    post(() -> {
                        if (hasWindowFocus() && state.equals("editing"))
                            getWindowInsetsController().show(android.view.WindowInsets.Type.ime());
                    });
                }
            }
            @Override public boolean onKeyPreIme(int keyCode, KeyEvent event) {
                if (keyCode == KeyEvent.KEYCODE_BACK || keyCode == KeyEvent.KEYCODE_BUTTON_B) {
                    if (event.getAction() == KeyEvent.ACTION_UP) state = "cancel";
                    return true;
                }
                return super.onKeyPreIme(keyCode, event);
            }
        };
        field.setSingleLine(true);
        field.setSaveEnabled(false);
        field.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS |
            (password ? InputType.TYPE_TEXT_VARIATION_PASSWORD : InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS));
        int action = password ? EditorInfo.IME_ACTION_DONE : EditorInfo.IME_ACTION_NEXT;
        field.setImeOptions(action | EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        field.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s,int start,int count,int after) {}
            public void afterTextChanged(Editable s) {}
            public void onTextChanged(CharSequence s,int start,int before,int count) {
                preview = password ? new String(new char[s.length()]).replace((char)0, '*') : s.toString();
            }
        });
        field.setOnEditorActionListener((view, id, event) -> {
            if (id != action || event != null || !state.equals("editing")) return true;
            String value = field.getText().toString();
            if (password ? value.isEmpty() : !android.util.Patterns.EMAIL_ADDRESS.matcher(value.trim()).matches()) {
                field.setError(password ? (french ? "Mot de passe requis" : "Password required")
                    : (french ? "E-mail invalide" : "Enter a valid email"));
                return true;
            }
            confirmed = value;
            state = "confirmed";
            return true;
        });
        dialog.setContentView(field);
        dialog.setCanceledOnTouchOutside(false);
        Window window = dialog.getWindow();
        window.clearFlags(WindowManager.LayoutParams.FLAG_ALT_FOCUSABLE_IM);
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        field.setFocusableInTouchMode(true);
        field.requestFocus();
        dialog.show();
    }

    private InputMethodManager ime() {
        return (InputMethodManager)activity.getSystemService(Context.INPUT_METHOD_SERVICE);
    }
    public String state() { return state; }
    public String preview() { return preview; }
    public String result() { return confirmed; }
    public void close() {
        state = "closed";
        confirmed = "";
        activity.runOnUiThread(() -> {
            if (field != null) {
                ime().hideSoftInputFromWindow(field.getWindowToken(),0);
                field.setText("");
                dialog.dismiss();
                field = null;
                dialog = null;
            }
            preview = "";
        });
    }
}
