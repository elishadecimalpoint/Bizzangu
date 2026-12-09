@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.staff

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.automirrored.outlined.OpenInNew
import androidx.compose.material.icons.outlined.ContentCopy
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.jsonOf
import com.bizzangu.app.data.list
import com.bizzangu.app.data.money
import com.bizzangu.app.data.niceDate
import com.bizzangu.app.data.statusLabel
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.data
import com.bizzangu.app.ui.common.Card
import com.bizzangu.app.ui.common.Field
import com.bizzangu.app.ui.common.KeyValue
import com.bizzangu.app.ui.common.Load
import com.bizzangu.app.ui.common.LoadView
import com.bizzangu.app.ui.common.Pill
import com.bizzangu.app.ui.common.SectionTitle
import com.bizzangu.app.ui.common.rememberLoad
import com.bizzangu.app.ui.common.statusColor
import kotlinx.coroutines.launch
import org.json.JSONObject

@Composable
private fun DetailScaffold(nav: NavHostController, title: String, snack: SnackbarHostState, content: @Composable (Modifier) -> Unit) {
    Scaffold(containerColor = Bz.Cloud, snackbarHost = { SnackbarHost(snack) }, topBar = {
        TopAppBar(title = { Text(title) }, navigationIcon = { IconButton(onClick = { nav.popBackStack() }) { Icon(Icons.AutoMirrored.Outlined.ArrowBack, "Back") } })
    }) { pad -> content(Modifier.padding(pad)) }
}

private fun copy(ctx: Context, text: String) {
    (ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("Bizzangu", text))
}

private fun open(ctx: Context, url: String) {
    runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
}

private fun addressText(a: JSONObject?): String {
    if (a == null) return ""
    return listOf("line1", "line2", "city", "region", "postcode", "country").map { a.str(it) }.filter { it.isNotBlank() }.joinToString(", ")
}

// ---------------------------------------------------------------- order

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun StaffOrderScreen(nav: NavHostController, id: Int) {
    val api = BizzanguApp.staff
    val state = rememberLoad(id) { api.obj("/api/orders/$id/") }
    val snack = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    var confirm by remember { mutableStateOf<String?>(null) }
    var note by remember { mutableStateOf("") }
    var payRef by remember { mutableStateOf("") }
    val title = state.data?.str("reference") ?: "Order"

    DetailScaffold(nav, title, snack) { mod ->
        LoadView(state, mod) { o ->
            val cur = o.str("currency")
            Column(mod.verticalScroll(rememberScrollState()).padding(16.dp)) {
                Card {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(o.str("reference"), style = MaterialTheme.typography.titleLarge, modifier = Modifier.weight(1f))
                        Pill(statusLabel(o.str("status")), statusColor(o.str("status")))
                    }
                    Text("${statusLabel(o.str("channel"))} · ${niceDate(o.str("placed_at").ifBlank { o.str("created_at") })}", color = Bz.Slate)
                    if (o.optBoolean("is_demo")) Text("Demonstration order", color = Bz.Orange, style = MaterialTheme.typography.bodySmall)
                }
                SectionTitle("Customer")
                Card {
                    Text(o.str("customer_name").ifBlank { "—" }, fontWeight = FontWeight.SemiBold)
                    Text(addressText(o.optJSONObject("shipping_address")), color = Bz.Slate)
                }
                SectionTitle("Items")
                Card {
                    o.list("items").forEach { KeyValue("${it.optInt("quantity")} × ${it.str("title")}", money(it.str("line_total"), cur)) }
                    Spacer(Modifier.height(6.dp))
                    KeyValue("Shipping", money(o.str("shipping_charged"), cur))
                    KeyValue("Tax", money(o.str("tax"), cur))
                    KeyValue("Total", money(o.str("total"), cur), bold = true)
                    KeyValue("Supplier cost", money(o.str("total_cost"), cur))
                    KeyValue("Contribution", money(o.str("gross_contribution"), cur), bold = true)
                }
                val shipments = o.list("shipments")
                if (shipments.isNotEmpty()) {
                    SectionTitle("Shipments")
                    shipments.forEach { s ->
                        Card(Modifier.padding(bottom = 8.dp)) {
                            Text("${s.str("carrier")} ${s.str("tracking_number")}".trim(), fontWeight = FontWeight.SemiBold)
                            Text(statusLabel(s.str("status")), color = Bz.Slate)
                        }
                    }
                }
                val next = o.optJSONArray("allowed_next_statuses")
                if (next != null && next.length() > 0) {
                    SectionTitle("Move order to")
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        for (i in 0 until next.length()) {
                            val s = next.optString(i)
                            OutlinedButton(onClick = { confirm = s; note = ""; payRef = "" }) { Text(statusLabel(s)) }
                        }
                    }
                }
                SectionTitle("History")
                Card {
                    o.list("status_history").forEach { h ->
                        Text("${statusLabel(h.str("from_status")).ifBlank { "New" }} → ${statusLabel(h.str("to_status"))}", fontWeight = FontWeight.SemiBold)
                        Text("${niceDate(h.str("created_at"))} ${h.str("note")}".trim(), color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                        Spacer(Modifier.height(6.dp))
                    }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }

    confirm?.let { target ->
        AlertDialog(
            onDismissRequest = { confirm = null },
            title = { Text("Mark as ${statusLabel(target)}?") },
            text = {
                Column {
                    if (target == "paid") Field(payRef, { payRef = it }, "Payment reference (M-Pesa, bank…)")
                    Field(note, { note = it }, "Note (optional)")
                }
            },
            confirmButton = {
                Button(onClick = {
                    confirm = null
                    scope.launch {
                        try {
                            val body = jsonOf("status" to target, "note" to note)
                            if (target == "paid") { body.put("payment_reference", payRef); body.put("payment_source", "manual") }
                            api.postObj("/api/orders/$id/transition/", body)
                            state.reload()
                            snack.showSnackbar("Order updated")
                        } catch (e: Exception) { snack.showSnackbar(e.message ?: "Could not update") }
                    }
                }) { Text("Confirm") }
            },
            dismissButton = { TextButton(onClick = { confirm = null }) { Text("Cancel") } },
        )
    }
}

// ---------------------------------------------------------------- purchase order

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PurchaseDetailScreen(nav: NavHostController, id: Int) {
    val api = BizzanguApp.staff
    val ctx = LocalContext.current
    val state = rememberLoad(id) { api.obj("/api/purchase-orders/$id/") }
    val snack = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    var dialog by remember { mutableStateOf("") }   // "placed" | "tracking" | "cancel" | "approve"
    var busy by remember { mutableStateOf(false) }

    fun act(path: String, body: JSONObject = JSONObject(), ok: String) {
        busy = true
        scope.launch {
            try {
                state.value = Load.Ok(api.postObj("/api/purchase-orders/$id/$path/", body))
                snack.showSnackbar(ok)
            } catch (e: Exception) { snack.showSnackbar(e.message ?: "Something went wrong") }
            busy = false
        }
    }

    val title = state.data?.str("reference") ?: "Supplier order"
    DetailScaffold(nav, title, snack) { mod ->
        LoadView(state, mod) { po ->
            val status = po.str("status")
            val automatic = po.optBoolean("automatic")
            val demo = po.optBoolean("order_is_demo")
            val manualish = status in listOf("manual", "needs_review", "failed") || (status == "placing" && !automatic)
            Column(mod.verticalScroll(rememberScrollState()).padding(16.dp)) {
                Card {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(po.str("supplier_name").ifBlank { "No supplier" }, style = MaterialTheme.typography.titleLarge, modifier = Modifier.weight(1f))
                        Pill(if (po.optBoolean("supplier_has_api")) "API supplier" else "Website supplier",
                            if (po.optBoolean("supplier_has_api")) Bz.Royal else Bz.Cocoa)
                    }
                    Spacer(Modifier.height(4.dp))
                    Pill(po.str("status_label"), statusColor(status))
                    Spacer(Modifier.height(6.dp))
                    TextButton(onClick = { nav.navigate(Routes.staffOrder(po.optInt("order"))) }) { Text("Customer order ${po.str("order_reference")} →") }
                    if (po.str("supplier_order_id").isNotBlank()) Text("Supplier order ${po.str("supplier_order_id")}", fontWeight = FontWeight.SemiBold)
                    if (po.str("review_reason").isNotBlank()) Text(po.str("review_reason"), color = Bz.Orange)
                }

                SectionTitle("Items to buy")
                Card {
                    po.list("lines").forEach { l ->
                        Text("${l.optInt("quantity")} × ${l.str("title")}", fontWeight = FontWeight.SemiBold)
                        Text(l.str("supplier_ref").ifBlank { "No supplier ID" }, color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                        val url = l.str("supplier_url")
                        if (url.isNotBlank()) {
                            Button(onClick = { open(ctx, url) }, colors = ButtonDefaults.buttonColors(containerColor = Bz.Royal50, contentColor = Bz.Royal),
                                shape = RoundedCornerShape(12.dp), modifier = Modifier.padding(vertical = 6.dp)) {
                                Icon(Icons.AutoMirrored.Outlined.OpenInNew, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Open supplier page")
                            }
                        } else if (!po.optBoolean("supplier_has_api")) {
                            Text("No supplier link saved — add one to the product's supplier offer on the website.", color = Bz.Orange, style = MaterialTheme.typography.bodySmall)
                        }
                        Spacer(Modifier.height(8.dp))
                    }
                    if (po.str("supplier_store_url").isNotBlank()) TextButton(onClick = { open(ctx, po.str("supplier_store_url")) }) { Text("Supplier store ↗") }
                    Text("Supplier links are visible to staff only — customers never see them.", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                }

                SectionTitle("Ship to")
                val s = po.optJSONObject("ship_to") ?: JSONObject()
                val shipText = listOf(s.str("name"), addressText(s), s.str("phone"), s.str("email")).filter { it.isNotBlank() }.joinToString("\n")
                Card {
                    Row(verticalAlignment = Alignment.Top) {
                        Text(shipText.ifBlank { "No address" }, modifier = Modifier.weight(1f))
                        IconButton(onClick = { copy(ctx, shipText); scope.launch { snack.showSnackbar("Address copied") } }) { Icon(Icons.Outlined.ContentCopy, "Copy address", tint = Bz.Royal) }
                    }
                }

                SectionTitle("Money")
                Card {
                    KeyValue("Customer paid", money(po.str("revenue_allocated"), po.str("revenue_currency")), bold = true)
                    KeyValue("Expected cost", money(po.str("expected_cost"), po.str("cost_currency")))
                    if (po.str("quoted_cost").isNotBlank()) KeyValue("Live supplier quote", money(po.str("quoted_cost"), po.str("cost_currency")))
                    if (po.str("actual_cost").isNotBlank()) KeyValue("Charged", money(po.str("actual_cost"), po.str("cost_currency")))
                    if (po.str("margin").isNotBlank()) KeyValue("Profit", money(po.str("margin"), po.str("revenue_currency")), bold = true)
                }

                if (po.str("tracking_number").isNotBlank()) {
                    SectionTitle("Tracking")
                    Card {
                        Text("${po.str("carrier")} ${po.str("tracking_number")}".trim(), fontWeight = FontWeight.SemiBold)
                        if (po.str("tracking_url").isNotBlank()) TextButton(onClick = { open(ctx, po.str("tracking_url")) }) { Text("Open tracking ↗") }
                    }
                }

                SectionTitle("Actions")
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (status in listOf("manual", "needs_review", "failed") && !automatic)
                        Button(enabled = !busy, onClick = { act("claim", ok = "Marked as being placed by you") }) { Text("I'm placing this now") }
                    if (status == "placing" && !automatic)
                        OutlinedButton(enabled = !busy, onClick = { act("release", ok = "Back in the queue") }) { Text("Put back in queue") }
                    if (manualish) OutlinedButton(onClick = { dialog = "placed" }) { Text("I placed it myself") }
                    if (status in listOf("needs_review", "failed") && !demo && po.optBoolean("supplier_has_api"))
                        Button(enabled = !busy, onClick = { act("retry", ok = "Retried") }) { Text("Retry checks & place") }
                    if (status == "needs_review" && !demo && po.optBoolean("supplier_has_api"))
                        OutlinedButton(enabled = !busy, onClick = { dialog = "approve" }) { Text("Place anyway") }
                    if (status in listOf("placed", "paid") && automatic)
                        OutlinedButton(enabled = !busy, onClick = { act("sync-tracking", ok = "Checked for tracking") }) { Text("Check tracking now") }
                    if (status in listOf("placed", "paid", "shipped") && !automatic)
                        OutlinedButton(onClick = { dialog = "tracking" }) { Text(if (po.str("tracking_number").isBlank()) "Add tracking" else "Update tracking") }
                    if (status in listOf("manual", "needs_review", "failed", "pending") || (status == "placing" && !automatic))
                        TextButton(onClick = { dialog = "cancel" }) { Text("Cancel", color = Bz.Red) }
                }

                SectionTitle("Timeline")
                Card {
                    po.list("events").forEach { e ->
                        Text(e.str("message"))
                        Text(niceDate(e.str("created_at")) + (e.strActor()), color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                        Spacer(Modifier.height(8.dp))
                    }
                }
                Spacer(Modifier.height(32.dp))

                when (dialog) {
                    "placed" -> PlacedDialog(po.str("cost_currency"), onDismiss = { dialog = "" }) { body -> dialog = ""; act("mark-placed", body, "Recorded") }
                    "tracking" -> TrackingDialog(onDismiss = { dialog = "" }) { body -> dialog = ""; act("add-tracking", body, "Tracking saved — customer emailed") }
                    "cancel" -> ConfirmDialog("Cancel this supplier order?", "It won't be bought. You can't undo this.", { dialog = "" }) {
                        dialog = ""; act("cancel", jsonOf("reason" to "Cancelled from the mobile app"), "Cancelled")
                    }
                    "approve" -> ConfirmDialog("Place even though a safety check failed?", po.str("review_reason"), { dialog = "" }) {
                        dialog = ""; act("approve", ok = "Placed")
                    }
                }
            }
        }
    }
}

private fun JSONObject.strActor(): String = str("actor_name").let { if (it.isBlank()) "" else " · $it" }

@Composable
private fun ConfirmDialog(title: String, body: String, onDismiss: () -> Unit, onConfirm: () -> Unit) {
    AlertDialog(onDismissRequest = onDismiss, title = { Text(title) }, text = { if (body.isNotBlank()) Text(body) },
        confirmButton = { Button(onClick = onConfirm) { Text("Yes") } }, dismissButton = { TextButton(onClick = onDismiss) { Text("No") } })
}

@Composable
private fun PlacedDialog(currency: String, onDismiss: () -> Unit, onSave: (JSONObject) -> Unit) {
    var orderId by remember { mutableStateOf("") }
    var cost by remember { mutableStateOf("") }
    var tracking by remember { mutableStateOf("") }
    var carrier by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Record the supplier order") },
        text = {
            Column {
                Field(orderId, { orderId = it }, "Supplier order number")
                Field(cost, { cost = it }, "Amount paid ($currency)", keyboard = KeyboardType.Decimal)
                Field(tracking, { tracking = it }, "Tracking number (if you have it)")
                Field(carrier, { carrier = it }, "Carrier")
            }
        },
        confirmButton = {
            Button(enabled = orderId.isNotBlank(), onClick = {
                val body = jsonOf("supplier_order_id" to orderId.trim(), "tracking_number" to tracking.trim(), "carrier" to carrier.trim())
                cost.trim().toBigDecimalOrNull()?.let { body.put("actual_cost", it.toPlainString()) }
                onSave(body)
            }) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun TrackingDialog(onDismiss: () -> Unit, onSave: (JSONObject) -> Unit) {
    var tracking by remember { mutableStateOf("") }
    var carrier by remember { mutableStateOf("") }
    var url by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Add tracking") },
        text = {
            Column {
                Text("The customer is emailed straight away.", color = Bz.Slate)
                Field(tracking, { tracking = it }, "Tracking number")
                Field(carrier, { carrier = it }, "Carrier")
                Field(url, { url = it }, "Tracking link (optional)", keyboard = KeyboardType.Uri)
            }
        },
        confirmButton = {
            Button(enabled = tracking.isNotBlank(), onClick = {
                onSave(jsonOf("tracking_number" to tracking.trim(), "carrier" to carrier.trim(), "tracking_url" to url.trim()))
            }) { Text("Save tracking") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
