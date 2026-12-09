package com.bizzangu.app.data

import android.content.Context
import android.content.SharedPreferences
import com.bizzangu.app.BuildConfig

object Settings {
    private lateinit var prefs: SharedPreferences

    fun init(ctx: Context) {
        prefs = ctx.getSharedPreferences("settings", Context.MODE_PRIVATE)
    }

    var storeUrl: String
        get() = prefs.getString("store_url", null)?.takeIf { it.isNotBlank() } ?: BuildConfig.STORE_URL
        set(v) = prefs.edit().putString("store_url", v.trim().trimEnd('/')).apply()

    var appUrl: String
        get() = prefs.getString("app_url", null)?.takeIf { it.isNotBlank() } ?: BuildConfig.APP_URL
        set(v) = prefs.edit().putString("app_url", v.trim().trimEnd('/')).apply()

    var country: String
        get() = prefs.getString("country", "") ?: ""
        set(v) = prefs.edit().putString("country", v.trim().uppercase()).apply()

    var staffUser: String
        get() = prefs.getString("staff_user", "") ?: ""
        set(v) = prefs.edit().putString("staff_user", v).apply()
}
