package com.bizzangu.app.data

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.Cookie
import okhttp3.CookieJar
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

class ApiException(message: String, val code: Int = 0) : Exception(message)

/**
 * Talks to the Bizzangu Django API with the same session + CSRF cookies the website uses.
 * Each instance keeps its own cookie store, so shopping and staff sign-ins never mix.
 */
class Api(ctx: Context, name: String, private val baseUrl: () -> String) {
    private val jar = PersistentCookieJar(ctx, name)
    private val http = OkHttpClient.Builder()
        .cookieJar(jar)
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(45, TimeUnit.SECONDS)
        .build()

    val base: String get() = baseUrl().trimEnd('/')

    fun absolute(url: String?): String? {
        if (url.isNullOrBlank()) return null
        return if (url.startsWith("http")) url else base + (if (url.startsWith("/")) url else "/$url")
    }

    suspend fun get(path: String): Any = call("GET", path, null)
    suspend fun post(path: String, body: JSONObject = JSONObject()): Any = call("POST", path, body)
    suspend fun obj(path: String): JSONObject = get(path) as? JSONObject ?: JSONObject()
    suspend fun arr(path: String): JSONArray = get(path) as? JSONArray ?: JSONArray()
    suspend fun postObj(path: String, body: JSONObject = JSONObject()): JSONObject = post(path, body) as? JSONObject ?: JSONObject()

    fun clearSession() = jar.clear()

    private fun csrf(url: HttpUrl): String? = jar.loadForRequest(url).firstOrNull { it.name == "csrftoken" }?.value

    private suspend fun call(method: String, path: String, body: JSONObject?): Any = withContext(Dispatchers.IO) {
        val url = (base + path).toHttpUrlOrNull() ?: throw ApiException("The server address is not valid. Check Account → Server.")
        if (method != "GET" && csrf(url) == null) {
            runCatching { execute("GET", "$base/api/auth/csrf/".toHttpUrlOrNull()!!, null) }
        }
        execute(method, url, body)
    }

    private fun execute(method: String, url: HttpUrl, body: JSONObject?): Any {
        val builder = Request.Builder().url(url)
            .header("Accept", "application/json")
            .header("Referer", "$base/")
            .header("Origin", base)
            .header("X-Requested-With", "BizzanguAndroid")
        csrf(url)?.let { builder.header("X-CSRFToken", it) }
        val reqBody = body?.toString()?.toRequestBody(JSON)
        builder.method(method, if (method == "GET") null else (reqBody ?: "{}".toRequestBody(JSON)))
        try {
            http.newCall(builder.build()).execute().use { resp ->
                val text = resp.body?.string().orEmpty()
                val parsed: Any = when {
                    text.isBlank() -> JSONObject()
                    text.trimStart().startsWith("[") -> runCatching { JSONArray(text) }.getOrElse { JSONObject() }
                    text.trimStart().startsWith("{") -> runCatching { JSONObject(text) }.getOrElse { JSONObject() }
                    else -> JSONObject()
                }
                if (!resp.isSuccessful) throw ApiException(errorMessage(parsed, resp.code), resp.code)
                return parsed
            }
        } catch (e: IOException) {
            throw ApiException("Can't reach Bizzangu. Check your internet connection.")
        }
    }

    companion object {
        private val JSON = "application/json; charset=utf-8".toMediaType()

        fun errorMessage(parsed: Any, code: Int): String {
            if (parsed is JSONObject) {
                if (parsed.has("detail")) return parsed.optString("detail")
                val keys = parsed.keys()
                if (keys.hasNext()) {
                    val k = keys.next()
                    val v = parsed.opt(k)
                    val msg = if (v is JSONArray && v.length() > 0) v.optString(0) else v.toString()
                    return if (k == "non_field_errors") msg else "${k.replace('_', ' ').replaceFirstChar { it.uppercase() }}: $msg"
                }
            }
            return when (code) {
                401, 403 -> "Please sign in again."
                404 -> "Not found."
                429 -> "Too many attempts. Please wait a minute and try again."
                in 500..599 -> "The server had a problem. Please try again shortly."
                else -> "Something went wrong ($code)."
            }
        }
    }
}

/** Cookies saved (encrypted with a Keystore key) so sign-ins survive app restarts. */
private class PersistentCookieJar(ctx: Context, name: String) : CookieJar {
    private val prefs = ctx.getSharedPreferences("cookies_v2_$name", Context.MODE_PRIVATE)
    private val cookies = mutableMapOf<String, Cookie>()

    init {
        // Remove the old unencrypted store from earlier versions.
        ctx.getSharedPreferences("cookies_$name", Context.MODE_PRIVATE).edit().clear().apply()
        prefs.all.forEach { (key, value) ->
            val parts = key.split("|", limit = 2)
            val url = "https://${parts[0]}/".toHttpUrlOrNull()
            val plain = (value as? String)?.let { SecureStore.decrypt(it) }
            val c = if (url != null && plain != null) Cookie.parse(url, plain) else null
            if (c != null && c.expiresAt > System.currentTimeMillis()) cookies[key] = c
        }
    }

    @Synchronized
    override fun saveFromResponse(url: HttpUrl, cookies: List<Cookie>) {
        val edit = prefs.edit()
        for (c in cookies) {
            val key = "${c.domain}|${c.name}"
            if (c.expiresAt < System.currentTimeMillis()) {
                this.cookies.remove(key); edit.remove(key)
            } else {
                this.cookies[key] = c; edit.putString(key, SecureStore.encrypt(c.toString()))
            }
        }
        edit.apply()
    }

    @Synchronized
    override fun loadForRequest(url: HttpUrl): List<Cookie> {
        val now = System.currentTimeMillis()
        return cookies.values.filter { it.expiresAt > now && it.matches(url) }
    }

    @Synchronized
    fun clear() {
        cookies.clear()
        prefs.edit().clear().apply()
    }
}

fun JSONObject.str(key: String): String = if (!has(key) || isNull(key)) "" else optString(key, "")
fun JSONObject.strOrNull(key: String): String? = str(key).ifBlank { null }
fun JSONArray.objects(): List<JSONObject> = (0 until length()).mapNotNull { optJSONObject(it) }
fun JSONObject.list(key: String): List<JSONObject> = optJSONArray(key)?.objects() ?: emptyList()
fun jsonOf(vararg pairs: Pair<String, Any?>): JSONObject = JSONObject().apply { pairs.forEach { (k, v) -> put(k, v ?: JSONObject.NULL) } }
