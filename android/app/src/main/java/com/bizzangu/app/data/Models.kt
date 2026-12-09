package com.bizzangu.app.data

import org.json.JSONObject
import java.math.BigDecimal
import java.text.NumberFormat
import java.time.OffsetDateTime
import java.time.format.DateTimeFormatter
import java.util.Currency
import java.util.Locale

data class Product(
    val sku: String, val name: String, val price: String, val currency: String, val image: String?,
    val category: String?, val categorySlug: String?, val rating: Double?, val reviewCount: Int,
    val inStock: Boolean, val stockLeft: Int?, val delivery: String, val isDemo: Boolean,
    val description: String = "", val images: List<String> = emptyList(),
    val specifications: List<Pair<String, String>> = emptyList(), val related: List<Product> = emptyList(),
) {
    companion object {
        fun from(o: JSONObject, abs: (String?) -> String?): Product {
            val specs = mutableListOf<Pair<String, String>>()
            o.optJSONObject("specifications")?.let { s -> s.keys().forEach { k -> specs += k to s.str(k) } }
            o.optJSONArray("specifications")?.objects()?.forEach { specs += it.str("name").ifBlank { it.str("label") } to it.str("value") }
            return Product(
                sku = o.str("sku"), name = o.str("name"), price = o.str("price"), currency = o.str("currency"),
                image = abs(o.strOrNull("image")), category = o.strOrNull("category"), categorySlug = o.strOrNull("category_slug"),
                rating = if (o.isNull("rating")) null else o.optDouble("rating"), reviewCount = o.optInt("review_count"),
                inStock = o.optBoolean("in_stock", true), stockLeft = if (o.isNull("stock_left")) null else o.optInt("stock_left"),
                delivery = o.str("delivery_estimate"), isDemo = o.optBoolean("is_demo"),
                description = o.str("description"),
                images = (o.optJSONArray("images")?.let { a -> (0 until a.length()).mapNotNull { abs(a.optString(it)) } } ?: emptyList()),
                specifications = specs,
                related = o.list("related").map { from(it, abs) },
            )
        }
    }
}

fun money(amount: String?, currency: String?): String {
    val value = amount?.toBigDecimalOrNull() ?: BigDecimal.ZERO
    return runCatching {
        NumberFormat.getCurrencyInstance(Locale.UK).apply { this.currency = Currency.getInstance(currency ?: "USD") }.format(value)
    }.getOrElse { "${currency ?: ""} ${value.setScale(2, java.math.RoundingMode.HALF_UP)}".trim() }
}

fun niceDate(iso: String?): String {
    if (iso.isNullOrBlank()) return ""
    return runCatching { OffsetDateTime.parse(iso).format(DateTimeFormatter.ofPattern("d MMM yyyy, HH:mm")) }.getOrElse { iso.take(16) }
}

fun statusLabel(s: String): String = s.replace('_', ' ').replaceFirstChar { it.uppercase() }
