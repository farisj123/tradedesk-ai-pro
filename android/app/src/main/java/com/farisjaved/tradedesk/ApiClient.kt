package com.farisjaved.tradedesk

import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

class ApiException(val code: Int, message: String) : Exception(message)

/** Talks to the real TradeDesk backend over HTTPS. Session cookie stored encrypted. */
class ApiClient(private val session: SessionStore) {
    private val base = BuildConfig.API_BASE_URL.trimEnd('/')
    private val io = Executors.newCachedThreadPool()
    private val main = Handler(Looper.getMainLooper())

    fun get(path: String, cb: (Result<JSONObject>) -> Unit) = call("GET", path, null, cb)
    fun post(path: String, body: JSONObject, cb: (Result<JSONObject>) -> Unit) = call("POST", path, body, cb)

    private fun call(method: String, path: String, body: JSONObject?, cb: (Result<JSONObject>) -> Unit) {
        io.execute {
            val result = try {
                val conn = URL(base + path).openConnection() as HttpURLConnection
                conn.connectTimeout = 20_000; conn.readTimeout = 45_000
                conn.requestMethod = method
                conn.setRequestProperty("Accept", "application/json")
                conn.setRequestProperty("User-Agent", "TradeDeskAIPro-Android/1.0")
                session.load()?.let { conn.setRequestProperty("Cookie", it) }
                if (method == "POST") {
                    conn.doOutput = true
                    conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    conn.outputStream.use { it.write((body ?: JSONObject()).toString().toByteArray(Charsets.UTF_8)) }
                }
                val code = conn.responseCode
                conn.headerFields["Set-Cookie"]?.firstOrNull { it.startsWith("session=") }?.let { raw ->
                    val value = raw.substringBefore(";")
                    if (value == "session=" || raw.contains("Max-Age=0", true)) session.clear()
                    else session.save(value)
                }
                val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                val text = stream?.let { BufferedReader(InputStreamReader(it, Charsets.UTF_8)).readText() }.orEmpty()
                conn.disconnect()
                val json = if (text.isBlank()) JSONObject() else JSONObject(text)
                if (code !in 200..299) throw ApiException(code,
                    json.optString("error", "Request failed ($code). Please try again."))
                Result.success(json)
            } catch (e: Exception) {
                Result.failure(if (e is ApiException) e else ApiException(0,
                    "Could not reach TradeDesk. Check your connection — the server may be waking up, then try again."))
            }
            main.post { cb(result) }
        }
    }
}
