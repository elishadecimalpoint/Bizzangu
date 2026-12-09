package com.bizzangu.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateListOf
import org.json.JSONArray
import org.json.JSONObject

data class CartLine(val sku: String, val name: String, val price: String, val currency: String, val image: String?, val quantity: Int)

/** Cart kept on the phone. Prices shown here are a preview — the server always re-prices at checkout. */
object Cart {
    private lateinit var prefs: SharedPreferences
    val lines = mutableStateListOf<CartLine>()
    const val MAX_QTY = 20

    fun init(ctx: Context) {
        prefs = ctx.getSharedPreferences("cart", Context.MODE_PRIVATE)
        val raw = prefs.getString("lines", "[]") ?: "[]"
        runCatching {
            JSONArray(raw).objects().forEach {
                lines.add(CartLine(it.str("sku"), it.str("name"), it.str("price"), it.str("currency"), it.strOrNull("image"), it.optInt("quantity", 1)))
            }
        }
    }

    val count: Int get() = lines.sumOf { it.quantity }

    fun add(p: Product, qty: Int = 1) {
        val i = lines.indexOfFirst { it.sku == p.sku }
        if (i >= 0) lines[i] = lines[i].copy(quantity = (lines[i].quantity + qty).coerceAtMost(MAX_QTY))
        else lines.add(CartLine(p.sku, p.name, p.price, p.currency, p.image, qty.coerceIn(1, MAX_QTY)))
        save()
    }

    fun setQty(sku: String, qty: Int) {
        val i = lines.indexOfFirst { it.sku == sku }
        if (i < 0) return
        if (qty <= 0) lines.removeAt(i) else lines[i] = lines[i].copy(quantity = qty.coerceAtMost(MAX_QTY))
        save()
    }

    fun clear() {
        lines.clear(); save()
    }

    fun itemsJson(): JSONArray = JSONArray().apply { lines.forEach { put(jsonOf("sku" to it.sku, "quantity" to it.quantity)) } }

    private fun save() {
        val arr = JSONArray()
        lines.forEach {
            arr.put(JSONObject().put("sku", it.sku).put("name", it.name).put("price", it.price)
                .put("currency", it.currency).put("image", it.image ?: JSONObject.NULL).put("quantity", it.quantity))
        }
        prefs.edit().putString("lines", arr.toString()).apply()
    }
}
