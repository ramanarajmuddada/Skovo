package com.skovoai.app;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.net.Uri;
import android.provider.MediaStore;
import android.webkit.MimeTypeMap;
import android.webkit.ValueCallback;
import android.webkit.WebView;
import androidx.activity.result.ActivityResult;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.core.content.FileProvider;
import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeWebChromeClient;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.LinkedHashSet;
import java.util.Set;

/**
 * A phone browser offers "Camera" next to the files when a page asks for a
 * picture; a WebView does not. This adds it to every upload that accepts images
 * (profile photo, support screenshot, documents). Everything else is left to
 * Capacitor's own handling.
 *
 * The camera app takes the picture, so SKOVO needs no camera permission.
 */
class UploadChromeClient extends BridgeWebChromeClient {

    /** The server refuses files over 10 MB, and phone cameras can exceed that. */
    private static final long SHRINK_ABOVE = 3 * 1024 * 1024;
    private static final int LONGEST_SIDE = 2560;

    private final Activity activity;
    private final ActivityResultLauncher<Intent> chooser;
    private ValueCallback<Uri[]> pending;
    private File photo;
    private Uri photoUri;

    /** Must be created in Activity.onCreate: it registers for a result. */
    UploadChromeClient(Bridge bridge) {
        super(bridge);
        activity = bridge.getActivity();
        chooser = bridge.registerForActivityResult(new ActivityResultContracts.StartActivityForResult(), this::onChosen);
    }

    @Override
    public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
        String[] types = mimeTypes(params.getAcceptTypes());
        if (params.isCaptureEnabled() || !takesImages(types)) {
            return super.onShowFileChooser(view, callback, params);
        }
        finish(null);                       // never leave an earlier request open

        Intent files = new Intent(Intent.ACTION_GET_CONTENT);
        files.addCategory(Intent.CATEGORY_OPENABLE);
        files.setType(types.length == 1 ? types[0] : "*/*");
        if (types.length > 1) files.putExtra(Intent.EXTRA_MIME_TYPES, types);
        if (params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
            files.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        }
        Intent choose = Intent.createChooser(files, null);
        Intent camera = cameraIntent();
        if (camera != null) choose.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[] { camera });

        pending = callback;
        try {
            chooser.launch(choose);
        } catch (Exception e) {
            finish(null);
        }
        return true;
    }

    private Intent cameraIntent() {
        try {
            File folder = new File(activity.getCacheDir(), "photos");
            if (!folder.isDirectory() && !folder.mkdirs()) return null;
            File[] old = folder.listFiles();
            if (old != null) {
                long dayAgo = System.currentTimeMillis() - 24 * 60 * 60 * 1000L;
                for (File f : old) if (f.lastModified() < dayAgo) f.delete();
            }
            photo = File.createTempFile("photo-", ".jpg", folder);
            photoUri = FileProvider.getUriForFile(activity, activity.getPackageName() + ".fileprovider", photo);
        } catch (Exception e) {
            photo = null;
            return null;                    // the file choices still work
        }
        Intent camera = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        camera.putExtra(MediaStore.EXTRA_OUTPUT, photoUri);
        camera.setClipData(ClipData.newRawUri("", photoUri));
        camera.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        return camera;
    }

    private void onChosen(ActivityResult result) {
        if (result.getResultCode() != Activity.RESULT_OK) {
            finish(null);
            return;
        }
        Intent data = result.getData();
        ClipData clip = data == null ? null : data.getClipData();
        Uri one = data == null ? null : data.getData();
        boolean fromCamera = photo != null && photo.length() > 0 && (one == null || one.equals(photoUri));
        if (fromCamera) {
            final File taken = photo;
            final Uri uri = photoUri;
            new Thread(() -> {
                if (taken.length() > SHRINK_ABOVE) shrink(taken);
                activity.runOnUiThread(() -> finish(new Uri[] { uri }));
            }).start();
        } else if (clip != null && clip.getItemCount() > 0) {
            Uri[] all = new Uri[clip.getItemCount()];
            for (int i = 0; i < all.length; i++) all[i] = clip.getItemAt(i).getUri();
            finish(all);
        } else {
            finish(one == null ? null : new Uri[] { one });
        }
    }

    private void finish(Uri[] files) {
        ValueCallback<Uri[]> callback = pending;
        pending = null;
        if (callback != null) callback.onReceiveValue(files);
    }

    /** ".jpg,.png" and "image/*" both end up as MIME types. */
    private static String[] mimeTypes(String[] accept) {
        Set<String> types = new LinkedHashSet<>();
        for (String entry : accept) {
            for (String part : entry.split(",")) {
                String type = part.trim().toLowerCase();
                if (type.startsWith(".")) type = MimeTypeMap.getSingleton().getMimeTypeFromExtension(type.substring(1));
                if (type != null && !type.isEmpty()) types.add(type);
            }
        }
        return types.toArray(new String[0]);
    }

    private static boolean takesImages(String[] types) {
        for (String type : types) if (type.startsWith("image/")) return true;
        return false;
    }

    /** Rewrites a large camera photo smaller and the right way up. */
    private static void shrink(File file) {
        try {
            String path = file.getAbsolutePath();
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inJustDecodeBounds = true;
            BitmapFactory.decodeFile(path, options);
            int longest = Math.max(options.outWidth, options.outHeight);
            options.inSampleSize = 1;
            while (longest / options.inSampleSize > LONGEST_SIDE) options.inSampleSize *= 2;
            options.inJustDecodeBounds = false;

            int turn = new ExifInterface(path).getAttributeInt(ExifInterface.TAG_ORIENTATION, 0);
            int degrees = turn == ExifInterface.ORIENTATION_ROTATE_90 ? 90
                : turn == ExifInterface.ORIENTATION_ROTATE_180 ? 180
                : turn == ExifInterface.ORIENTATION_ROTATE_270 ? 270 : 0;

            Bitmap picture = BitmapFactory.decodeFile(path, options);
            if (picture == null) return;
            if (degrees != 0) {
                Matrix matrix = new Matrix();
                matrix.postRotate(degrees);
                picture = Bitmap.createBitmap(picture, 0, 0, picture.getWidth(), picture.getHeight(), matrix, true);
            }
            try (OutputStream out = new FileOutputStream(file)) {
                picture.compress(Bitmap.CompressFormat.JPEG, 85, out);
            }
            picture.recycle();
        } catch (IOException | RuntimeException | OutOfMemoryError e) {
            // Send the photo as the camera wrote it.
        }
    }
}
