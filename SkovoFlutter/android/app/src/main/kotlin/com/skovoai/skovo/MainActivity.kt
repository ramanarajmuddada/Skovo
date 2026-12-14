package com.skovoai.skovo

import android.content.ContentValues
import android.os.Build
import android.provider.MediaStore
import android.util.Base64
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        // Saves a file the page built itself ("Download my data") into Downloads.
        // Android 10+ needs no storage permission. Older versions answer false and
        // the Dart side hands the file to the share sheet instead.
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "skovo/files")
            .setMethodCallHandler { call, result ->
                if (call.method != "saveToDownloads") { result.notImplemented(); return@setMethodCallHandler }
                if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) { result.success(false); return@setMethodCallHandler }
                try {
                    val name = (call.argument<String>("name") ?: "skovo-file").replace(Regex("[^A-Za-z0-9._ -]"), "_").ifEmpty { "skovo-file" }
                    val type = call.argument<String>("type").orEmpty().ifEmpty { "application/octet-stream" }
                    val bytes = Base64.decode(call.argument<String>("base64") ?: "", Base64.DEFAULT)
                    val row = ContentValues().apply {
                        put(MediaStore.Downloads.DISPLAY_NAME, name)
                        put(MediaStore.Downloads.MIME_TYPE, type)
                    }
                    val uri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, row)
                    contentResolver.openOutputStream(uri!!)!!.use { it.write(bytes) }
                    result.success(true)
                } catch (e: Exception) {
                    result.error("save_failed", e.message, null)
                }
            }
    }
}
