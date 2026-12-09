package com.bizzangu.app.ui.shop

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.Remove
import androidx.compose.material3.FilledTonalIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import coil.compose.AsyncImage
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Cart
import com.bizzangu.app.data.Settings
import com.bizzangu.app.data.jsonOf
import com.bizzangu.app.data.money
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.BigButton
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.Card
import com.bizzangu.app.ui.common.EmptyView
import com.bizzangu.app.ui.common.Field
import com.bizzangu.app.ui.common.KeyValue
import kotlinx.coroutines.delay
import org.json.JSONObject

@Composable
fun CartTab(nav: NavHostController, onShop: () -> Unit) {
    var country by remember { mutableStateOf(Settings.country) }
    var code by remember { mutableStateOf("") }
    var quote by remember { mutableStateOf<JSONObject?>(null) }
    var error by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        snapshotFlow { Triple(Cart.lines.toList(), country, code) }.collect { (lines, c, d) ->
            if (lines.isEmpty()) { quote = null; return@collect }
            delay(400)
            try {
                quote = BizzanguApp.store.postObj("/api/store/quote/",
                    jsonOf("items" to Cart.itemsJson(), "country" to c.trim().uppercase(), "discount_code" to d.trim()))
                error = null
            } catch (e: Exception) {
                error = e.message
            }
        }
    }

    Column(Modifier.fillMaxSize()) {
        Column(Modifier.background(Bz.storeGradient).statusBarsPadding().padding(20.dp)) {
            Text("Your cart", style = MaterialTheme.typography.headlineMedium, color = androidx.compose.ui.graphics.Color.White)
            Text("${Cart.count} item${if (Cart.count == 1) "" else "s"}", color = androidx.compose.ui.graphics.Color.White.copy(alpha = 0.75f))
        }
        if (Cart.lines.isEmpty()) {
            EmptyView("Your cart is empty", "Browse the store and add something you like.")
            BigButton("Start shopping", Modifier.padding(horizontal = 24.dp), container = Bz.Cocoa, onClick = onShop)
        } else LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            items(Cart.lines, key = { it.sku }) { l ->
                Card {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        AsyncImage(l.image, l.name, contentScale = ContentScale.Crop,
                            modifier = Modifier.size(64.dp).clip(RoundedCornerShape(14.dp)).background(Bz.Cocoa50))
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text(l.name, style = MaterialTheme.typography.titleSmall, maxLines = 2)
                            Text(money(l.price, l.currency), color = Bz.Royal)
                        }
                        IconButton(onClick = { Cart.setQty(l.sku, 0) }) { Icon(Icons.Outlined.DeleteOutline, "Remove", tint = Bz.Slate) }
                    }
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 6.dp)) {
                        FilledTonalIconButton(onClick = { Cart.setQty(l.sku, l.quantity - 1) }, modifier = Modifier.size(34.dp)) { Icon(Icons.Outlined.Remove, "Less") }
                        Text("${l.quantity}", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(horizontal = 14.dp))
                        FilledTonalIconButton(onClick = { Cart.setQty(l.sku, l.quantity + 1) }, enabled = l.quantity < Cart.MAX_QTY, modifier = Modifier.size(34.dp)) { Icon(Icons.Outlined.Add, "More") }
                        Spacer(Modifier.weight(1f))
                        val line = quote?.optJSONArray("lines")?.let { a -> (0 until a.length()).map { a.getJSONObject(it) }.firstOrNull { it.str("sku") == l.sku } }
                        Text(money(line?.str("line_total") ?: (l.price.toBigDecimalOrNull()?.multiply(l.quantity.toBigDecimal())?.toPlainString()), l.currency),
                            style = MaterialTheme.typography.titleMedium)
                    }
                }
            }
            item {
                Card {
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Field(country, { country = it.take(2).uppercase(); Settings.country = country }, "Country (e.g. KE, GB)", Modifier.weight(1f))
                        Field(code, { code = it.uppercase() }, "Discount code", Modifier.weight(1f))
                    }
                    Spacer(Modifier.height(10.dp))
                    val q = quote
                    if (q != null) {
                        val cur = q.str("currency")
                        KeyValue("Subtotal", money(q.str("subtotal"), cur))
                        if ((q.str("discount").toDoubleOrNull() ?: 0.0) > 0) KeyValue("Discount ${q.str("discount_code")}", "−" + money(q.str("discount"), cur))
                        if (q.str("discount_error").isNotBlank()) Text(q.str("discount_error"), color = Bz.Orange, style = MaterialTheme.typography.bodySmall)
                        KeyValue("Shipping" + (q.str("shipping_zone").takeIf { it.isNotBlank() }?.let { " · $it" } ?: ""), money(q.str("shipping"), cur))
                        if ((q.str("tax").toDoubleOrNull() ?: 0.0) > 0) KeyValue(q.str("tax_label").ifBlank { "Tax" }, money(q.str("tax"), cur))
                        KeyValue("Total", money(q.str("total"), cur), bold = true)
                        if (q.str("delivery_estimate").isNotBlank()) Text("Delivery: ${q.str("delivery_estimate")}", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                    }
                    error?.let { Text(it, color = Bz.Red, style = MaterialTheme.typography.bodySmall) }
                }
            }
            item {
                BigButton("Checkout", container = Bz.Cocoa) {
                    CheckoutDraft.discount = code; CheckoutDraft.country = country
                    nav.navigate(Routes.CHECKOUT)
                }
                Spacer(Modifier.height(4.dp))
                Text("Secure payment by Paystack. Final prices are confirmed at checkout.", color = Bz.Slate,
                    style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(8.dp))
            }
        }
    }
}

/** Carries the cart's country and code into checkout. */
object CheckoutDraft {
    var country: String = ""
    var discount: String = ""
}
