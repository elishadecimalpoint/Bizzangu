@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.staff

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Dashboard
import androidx.compose.material.icons.outlined.Logout
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.Receipt
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.ShoppingCartCheckout
import androidx.compose.material.icons.outlined.Storefront
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.ApiException
import com.bizzangu.app.data.list
import com.bizzangu.app.data.money
import com.bizzangu.app.data.niceDate
import com.bizzangu.app.data.statusLabel
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.data
import com.bizzangu.app.ui.common.Card
import com.bizzangu.app.ui.common.EmptyView
import com.bizzangu.app.ui.common.FadeIn
import com.bizzangu.app.ui.common.Load
import com.bizzangu.app.ui.common.LoadView
import com.bizzangu.app.ui.common.Pill
import com.bizzangu.app.ui.common.SectionTitle
import com.bizzangu.app.ui.common.rememberLoad
import com.bizzangu.app.ui.common.statusColor
import com.bizzangu.app.ui.shop.MenuRow
import kotlinx.coroutines.launch
import org.json.JSONObject
import java.net.URLEncoder

@Composable
fun StaffHomeScreen(nav: NavHostController) {
    val api = BizzanguApp.staff
    val me = rememberLoad {
        try { api.obj("/api/auth/me/") } catch (e: ApiException) {
            if (e.code == 401 || e.code == 403) null else throw e
        }
    }
    val user = me.data
    LaunchedEffect(me.value) {
        if (me.value is Load.Ok && user == null) nav.navigate(Routes.STAFF_LOGIN) { popUpTo(Routes.STAFF) { inclusive = true } }
    }
    var tab by rememberSaveable { mutableStateOf(0) }

    Scaffold(
        containerColor = Bz.Cloud,
        bottomBar = {
            NavigationBar(containerColor = Color.White, tonalElevation = 0.dp) {
                val c = NavigationBarItemDefaults.colors(selectedIconColor = Bz.Royal, indicatorColor = Bz.Royal100)
                NavigationBarItem(tab == 0, { tab = 0 }, { Icon(Icons.Outlined.Dashboard, null) }, label = { Text("Overview") }, colors = c)
                NavigationBarItem(tab == 1, { tab = 1 }, { Icon(Icons.Outlined.Receipt, null) }, label = { Text("Orders") }, colors = c)
                NavigationBarItem(tab == 2, { tab = 2 }, { Icon(Icons.Outlined.ShoppingCartCheckout, null) }, label = { Text("Purchasing") }, colors = c)
                NavigationBarItem(tab == 3, { tab = 3 }, { Icon(Icons.Outlined.Person, null) }, label = { Text("Me") }, colors = c)
            }
        },
    ) { pad ->
        Box(Modifier.padding(pad)) {
            LoadView(me) { u ->
                if (u != null) AnimatedContent(tab, transitionSpec = { fadeIn() togetherWith fadeOut() }, label = "staff") { t ->
                    when (t) {
                        0 -> Overview(nav, u) { tab = 2 }
                        1 -> OrdersList(nav)
                        2 -> PurchasingList(nav)
                        else -> MeTab(nav, u)
                    }
                }
            }
        }
    }
}

@Composable
private fun OpsHeader(title: String, subtitle: String, content: @Composable () -> Unit = {}) {
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(bottomStart = 28.dp, bottomEnd = 28.dp)).background(Bz.opsGradient)
        .statusBarsPadding().padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 20.dp)) {
        Text("BIZZANGU OPERATIONS", color = Bz.Sky, style = MaterialTheme.typography.labelSmall)
        Text(title, color = Color.White, style = MaterialTheme.typography.headlineMedium)
        Text(subtitle, color = Color.White.copy(alpha = 0.7f))
        content()
    }
}

@Composable
private fun Stat(label: String, value: String, tint: Color, modifier: Modifier = Modifier, onClick: (() -> Unit)? = null) {
    Surface(modifier.then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier), shape = RoundedCornerShape(18.dp), color = Color.White, shadowElevation = 1.dp) {
        Column(Modifier.padding(14.dp)) {
            Text(label, color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
            Text(value, style = MaterialTheme.typography.headlineSmall, color = tint)
        }
    }
}

@Composable
private fun Overview(nav: NavHostController, user: JSONObject, openPurchasing: () -> Unit) {
    val api = BizzanguApp.staff
    val data = rememberLoad {
        val d = api.obj("/api/dashboard/")
        val attention = api.obj("/api/purchase-orders/?status=needs_review&page_size=1").optInt("count")
        val manual = api.obj("/api/purchase-orders/?queue=manual&page_size=1").optInt("count")
        Triple(d, attention, manual)
    }
    var refreshing by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    PullToRefreshBox(refreshing, onRefresh = { refreshing = true; data.reload(); scope.launch { kotlinx.coroutines.delay(600); refreshing = false } }) {
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
            OpsHeader("Hello, ${user.str("first_name").ifBlank { user.str("username") }}", statusLabel(user.str("role")))
            LoadView(data, Modifier.height(300.dp)) { (d, attention, manual) ->
                val o = d.optJSONObject("orders") ?: JSONObject()
                Column(Modifier.padding(16.dp)) {
                    if (attention + manual > 0) {
                        Surface(Modifier.fillMaxWidth().clickable(onClick = openPurchasing), color = Bz.Cocoa50, shape = RoundedCornerShape(18.dp)) {
                            Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Outlined.ShoppingCartCheckout, null, tint = Bz.Cocoa)
                                Spacer(Modifier.width(12.dp))
                                Column(Modifier.weight(1f)) {
                                    Text("Supplier orders waiting", fontWeight = FontWeight.Bold, color = Bz.Espresso)
                                    Text("$attention need review · $manual to place by hand", color = Bz.Cocoa)
                                }
                                Text("Open", color = Bz.Royal, fontWeight = FontWeight.SemiBold)
                            }
                        }
                        Spacer(Modifier.height(12.dp))
                    }
                    SectionTitle("Orders")
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Stat("Total", "${o.optInt("total")}", Bz.Ink, Modifier.weight(1f))
                        Stat("Pending", "${o.optInt("pending")}", Bz.Orange, Modifier.weight(1f))
                    }
                    Spacer(Modifier.height(10.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Stat("Processing", "${o.optInt("processing")}", Bz.Royal, Modifier.weight(1f))
                        Stat("Shipped", "${o.optInt("shipped")}", Bz.Azure, Modifier.weight(1f))
                        Stat("Delivered", "${o.optInt("delivered")}", Bz.Green, Modifier.weight(1f))
                    }
                    SectionTitle("Revenue")
                    val rev = d.list("revenue_by_currency")
                    if (rev.isEmpty()) Text("No paid orders yet.", color = Bz.Slate)
                    rev.forEach { r ->
                        Card(Modifier.padding(bottom = 10.dp)) {
                            Text(money(r.str("revenue"), r.str("currency")), style = MaterialTheme.typography.headlineSmall, color = Bz.Royal)
                            Text("Refunds ${money(r.str("refunds"), r.str("currency"))} · Fees ${money(r.str("fees"), r.str("currency"))}", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                        }
                    }
                    SectionTitle("Business")
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Stat("Customers", "${d.optInt("customers")}", Bz.Ink, Modifier.weight(1f))
                        Stat("Products", "${d.optInt("products")}", Bz.Cocoa, Modifier.weight(1f))
                        Stat("Suppliers", "${d.optInt("active_suppliers")}", Bz.Espresso, Modifier.weight(1f))
                    }
                    if (d.optBoolean("includes_demo_data")) {
                        Spacer(Modifier.height(10.dp))
                        Text("Includes demonstration data.", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

private val ORDER_FILTERS = listOf("" to "All", "paid" to "Paid", "processing" to "Processing", "supplier_confirmed" to "Supplier confirmed",
    "shipped" to "Shipped", "delivered" to "Delivered", "payment_pending" to "Awaiting payment", "cancelled" to "Cancelled")

@Composable
private fun OrdersList(nav: NavHostController) {
    var search by rememberSaveable { mutableStateOf("") }
    var status by rememberSaveable { mutableStateOf("") }
    val api = BizzanguApp.staff
    val rows = rememberLoad(search, status) {
        if (search.isNotEmpty()) kotlinx.coroutines.delay(350)
        api.obj("/api/orders/?ordering=-created_at&search=${URLEncoder.encode(search, "UTF-8")}&status=$status").list("results")
    }
    Column(Modifier.fillMaxSize()) {
        OpsHeader("Orders", "Every channel in one place") {
            Spacer(Modifier.height(12.dp))
            OutlinedTextField(search, { search = it }, singleLine = true, placeholder = { Text("Reference, customer, email…") },
                leadingIcon = { Icon(Icons.Outlined.Search, null) }, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp),
                colors = OutlinedTextFieldDefaults.colors(focusedContainerColor = Color.White, unfocusedContainerColor = Color.White, unfocusedBorderColor = Color.Transparent))
        }
        LazyRow(contentPadding = PaddingValues(16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(ORDER_FILTERS) { (v, label) ->
                FilterChip(status == v, { status = v }, label = { Text(label) }, shape = RoundedCornerShape(50),
                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = Bz.Royal, selectedLabelColor = Color.White, containerColor = Color.White))
            }
        }
        LoadView(rows) { list ->
            if (list.isEmpty()) EmptyView("No orders", "Nothing matches this filter.")
            LazyColumn(contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                itemsIndexed(list, key = { _, o -> o.optInt("id") }) { i, o ->
                    FadeIn(i) {
                        Surface(Modifier.fillMaxWidth().clickable { nav.navigate(Routes.staffOrder(o.optInt("id"))) }, shape = RoundedCornerShape(18.dp), color = Color.White, shadowElevation = 1.dp) {
                            Column(Modifier.padding(14.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text(o.str("reference"), style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                                    if (o.optBoolean("is_demo")) { Pill("Demo", Bz.Slate); Spacer(Modifier.width(6.dp)) }
                                    Pill(statusLabel(o.str("status")), statusColor(o.str("status")))
                                }
                                Spacer(Modifier.height(4.dp))
                                Row {
                                    Text(o.str("customer_name").ifBlank { "No customer" }, color = Bz.Slate, modifier = Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    Text(money(o.str("total"), o.str("currency")), fontWeight = FontWeight.SemiBold)
                                }
                                Text("${statusLabel(o.str("channel"))} · ${niceDate(o.str("placed_at").ifBlank { o.str("created_at") })}", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }
        }
    }
}

private val PO_TABS = listOf("attention" to "Needs attention", "manual" to "Place manually", "active" to "In progress", "shipped" to "Shipped", "all" to "All")

@Composable
private fun PurchasingList(nav: NavHostController) {
    var tab by rememberSaveable { mutableStateOf("attention") }
    val api = BizzanguApp.staff
    val rows = rememberLoad(tab) {
        val q = when (tab) { "attention" -> "status=needs_review"; "manual" -> "queue=manual"; "shipped" -> "status=shipped"; else -> "" }
        val all = api.obj("/api/purchase-orders/?ordering=-created_at&$q").list("results")
        if (tab == "active") all.filter { it.str("status") in listOf("pending", "placing", "placed", "paid", "failed") && !(it.str("status") == "placing" && !it.optBoolean("automatic")) } else all
    }
    Column(Modifier.fillMaxSize()) {
        OpsHeader("Supplier purchasing", "API suppliers are bought automatically; website suppliers are queued for you")
        LazyRow(contentPadding = PaddingValues(16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(PO_TABS) { (v, label) ->
                FilterChip(tab == v, { tab = v }, label = { Text(label) }, shape = RoundedCornerShape(50),
                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = Bz.Royal, selectedLabelColor = Color.White, containerColor = Color.White))
            }
        }
        LoadView(rows) { list ->
            if (list.isEmpty()) EmptyView("All clear", "Nothing here right now.")
            LazyColumn(contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                itemsIndexed(list, key = { _, p -> p.optInt("id") }) { i, p ->
                    FadeIn(i) { PurchaseCard(p) { nav.navigate(Routes.purchase(p.optInt("id"))) } }
                }
            }
        }
    }
}

@Composable
fun PurchaseCard(p: JSONObject, onClick: () -> Unit) {
    Surface(Modifier.fillMaxWidth().clickable(onClick = onClick), shape = RoundedCornerShape(18.dp), color = Color.White, shadowElevation = 1.dp) {
        Column(Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(p.str("reference"), style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                Pill(if (p.optBoolean("supplier_has_api")) "API" else "Website", if (p.optBoolean("supplier_has_api")) Bz.Royal else Bz.Cocoa)
                Spacer(Modifier.width(6.dp))
                Pill(p.str("status_label"), statusColor(p.str("status")))
            }
            Spacer(Modifier.height(4.dp))
            Text("${p.str("supplier_name").ifBlank { "No supplier" }} · order ${p.str("order_reference")}", color = Bz.Slate)
            Row {
                Text("Customer paid ${money(p.str("revenue_allocated"), p.str("revenue_currency"))}", style = MaterialTheme.typography.bodySmall, modifier = Modifier.weight(1f))
                val m = p.str("margin")
                if (m.isNotBlank()) Text("Profit ${money(m, p.str("revenue_currency"))}", style = MaterialTheme.typography.bodySmall,
                    color = if ((m.toDoubleOrNull() ?: 0.0) > 0) Bz.Green else Bz.Red, fontWeight = FontWeight.SemiBold)
            }
            if (p.str("review_reason").isNotBlank()) Text(p.str("review_reason"), color = Bz.Orange, style = MaterialTheme.typography.bodySmall)
        }
    }
}

@Composable
private fun MeTab(nav: NavHostController, user: JSONObject) {
    val scope = rememberCoroutineScope()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        OpsHeader(user.str("username"), "${statusLabel(user.str("role"))} · ${user.str("email")}")
        Column(Modifier.padding(16.dp)) {
            Card {
                Text("Two-factor sign-in", style = MaterialTheme.typography.titleSmall)
                Text(if (user.optBoolean("totp_enabled")) "On — ${user.optInt("recovery_codes_left")} recovery codes left" else "Off — turn it on from Security on the website",
                    color = if (user.optBoolean("totp_enabled")) Bz.Green else Bz.Orange)
            }
            Spacer(Modifier.height(12.dp))
            MenuRow(Icons.Outlined.Storefront, "Back to the store", "Shop as a customer") { nav.popBackStack(Routes.SHOP, false) }
            Spacer(Modifier.height(8.dp))
            MenuRow(Icons.Outlined.Logout, "Sign out", "End this staff session on this phone") {
                scope.launch {
                    runCatching { BizzanguApp.staff.post("/api/auth/logout/") }
                    BizzanguApp.staff.clearSession()
                    nav.navigate(Routes.STAFF_LOGIN) { popUpTo(Routes.STAFF) { inclusive = true } }
                }
            }
        }
    }
}
