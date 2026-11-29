package com.se.ebookmanager;

import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageInstaller;
import android.net.Uri;
import android.os.Build;
import android.util.Log;

import androidx.core.content.FileProvider;

import com.facebook.react.bridge.Promise;
import com.facebook.react.bridge.ReactApplicationContext;
import com.facebook.react.bridge.ReactContextBaseJavaModule;
import com.facebook.react.bridge.ReactMethod;
import com.facebook.react.bridge.ReadableArray;

import java.io.File;
import java.io.FileInputStream;
import java.io.OutputStream;

/**
 * [sem-next] 스플릿(XAPK/AAB) 설치 지원.
 * react-native-apk-installer-n 은 단일 파일 ACTION_VIEW 만 지원해서,
 * 2026년 기준 대부분의 이북 앱(XAPK)을 설치할 수 없다. 이 모듈은
 * PackageInstaller 세션에 base + config splits 를 한 번에 밀어넣는다.
 */
public class SplitInstallerModule extends ReactContextBaseJavaModule {

    private static final String TAG = "SplitInstaller";
    private static final String ACTION_RESULT = "com.se.ebookmanager.SPLIT_INSTALL_RESULT";

    private Promise pendingPromise = null;
    private BroadcastReceiver receiver = null;

    public SplitInstallerModule(ReactApplicationContext reactContext) {
        super(reactContext);
    }

    @Override
    public String getName() {
        return "SplitInstaller";
    }

    /** 여러 APK(base + splits)를 하나의 세션으로 설치. 경로 배열의 첫 항목을 base 로 가정하지 않는다(시스템이 판별). */
    @ReactMethod
    public void install(ReadableArray paths, Promise promise) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.LOLLIPOP) {
            promise.reject("E_UNSUPPORTED", "API 21 미만에서는 스플릿 설치를 지원하지 않습니다.");
            return;
        }
        Context ctx = getReactApplicationContext();
        try {
            if (paths == null || paths.size() == 0) {
                promise.reject("E_ARGS", "설치할 APK 경로가 없습니다.");
                return;
            }
            String[] files = new String[paths.size()];
            for (int i = 0; i < paths.size(); i++) {
                files[i] = paths.getString(i);
                File f = new File(files[i]);
                if (!f.exists() || f.length() == 0) {
                    promise.reject("E_FILE", "파일이 없습니다: " + files[i]);
                    return;
                }
            }

            PackageInstaller installer = ctx.getPackageManager().getPackageInstaller();
            PackageInstaller.SessionParams params =
                    new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
            int sessionId = installer.createSession(params);
            PackageInstaller.Session session = installer.openSession(sessionId);
            try {
                byte[] buffer = new byte[64 * 1024];
                for (String path : files) {
                    File f = new File(path);
                    FileInputStream in = new FileInputStream(f);
                    try {
                        OutputStream out = session.openWrite(f.getName(), 0, f.length());
                        try {
                            int len;
                            while ((len = in.read(buffer)) > 0) {
                                out.write(buffer, 0, len);
                            }
                            session.fsync(out);
                        } finally {
                            out.close();
                        }
                    } finally {
                        in.close();
                    }
                }
                pendingPromise = promise;
                registerResultReceiver(ctx, sessionId);
                Intent resultIntent = new Intent(ACTION_RESULT).setPackage(ctx.getPackageName());
                PendingIntent pending = PendingIntent.getBroadcast(
                        ctx, sessionId, resultIntent, PendingIntent.FLAG_UPDATE_CURRENT);
                session.commit(pending.getIntentSender());
                Log.i(TAG, "commit session " + sessionId + " (" + files.length + " apk)");
            } finally {
                session.close();
            }
        } catch (Exception e) {
            Log.e(TAG, "install failed", e);
            promise.reject("E_INSTALL", e);
        }
    }

    /** 단일 APK 폴백 (API 16~20 및 스플릿이 아닌 경우). */
    @ReactMethod
    public void installSingle(String filePath, Promise promise) {
        try {
            Context ctx = getReactApplicationContext();
            File apkFile = new File(filePath);
            if (!apkFile.exists()) {
                promise.reject("E_FILE", "파일이 없습니다: " + filePath);
                return;
            }
            Intent intent = new Intent(Intent.ACTION_VIEW);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            Uri apkUri;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                String authority = ctx.getPackageName() + ".fileprovider";
                apkUri = FileProvider.getUriForFile(ctx, authority, apkFile);
            } else {
                apkUri = Uri.fromFile(apkFile);
            }
            intent.setDataAndType(apkUri, "application/vnd.android.package-archive");
            ctx.startActivity(intent);
            promise.resolve(true);
        } catch (Exception e) {
            promise.reject("E_INSTALL", e);
        }
    }

    private void registerResultReceiver(final Context ctx, final int sessionId) {
        unregisterResultReceiver();
        receiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                int status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, -1);
                String message = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);

                if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                    // 시스템 설치 확인 다이얼로그를 띄운다.
                    Intent confirm = intent.getParcelableExtra(Intent.EXTRA_INTENT);
                    if (confirm != null) {
                        confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        ctx.startActivity(confirm);
                    }
                    return; // 최종 결과는 다음 브로드캐스트로 온다
                }

                Promise p = pendingPromise;
                pendingPromise = null;
                unregisterResultReceiver();

                if (p == null) return;
                if (status == PackageInstaller.STATUS_SUCCESS) {
                    p.resolve("success");
                } else {
                    p.reject("E_INSTALL_STATUS", "status=" + status + " msg=" + message);
                }
            }
        };
        IntentFilter filter = new IntentFilter(ACTION_RESULT);
        // compileSdk 29 에서는 Context.RECEIVER_NOT_EXPORTED 상수가 없다.
        // targetSdk 29 이므로 구형 registerReceiver 로 충분(API 33+ 에서도 허용됨).
        ctx.registerReceiver(receiver, filter);
    }

    private void unregisterResultReceiver() {
        if (receiver != null) {
            try {
                getReactApplicationContext().unregisterReceiver(receiver);
            } catch (Exception ignored) {
            }
            receiver = null;
        }
    }

    @Override
    public void onCatalystInstanceDestroy() {
        unregisterResultReceiver();
        super.onCatalystInstanceDestroy();
    }
}
