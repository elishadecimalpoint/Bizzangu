@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.shop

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
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.itemsIndexed
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.outlined.AccountCircle
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.LocalShipping
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.ShoppingBag
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import coil.compose.AsyncImage
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Cart
import com.bizzangu.app.data.Product
import com.bizzangu.app.data.money
import com.bizzangu.app.data.objects
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.data
import com.bizzangu.app.ui.common.EmptyView
import com.bizzangu.app.ui.common.FadeIn
import com.bizzangu.app.ui.common.LoadView
import com.bizzangu.app.ui.common.Pill
import com.bizzangu.app.ui.common.rememberLoad
import java.net.URLEncoder

@Composable
fun ShopScreen(nav: NavHostController) {
    var tab by rememberSaveable { mutableStateOf(0) }
    Scaffold(
        containerColor = Bz.Cloud,
        bottomBar = {
            NavigationBar(containerColor = Color.White, tonalElevation = 0.dp) {
                val colors = NavigationBarItemDefaults.colors(selectedIconColor = Bz.Cocoa, selectedTextColor = Bz.Espresso, indicatorColor = Bz.Cocoa100)
                NavigationBarItem(tab == 0, { tab = 0 }, { Icon(Icons.Outlined.Home, null) }, label = { Text("Shop") }, colors = colors)
                NavigationBarItem(tab == 1, { tab = 1 }, {
                    BadgedBox(badge = { if (Cart.count > 0) Badge(containerColor = Bz.Sky, contentColor = Bz.Ink) { Text("${Cart.count}") } }) {
                        Icon(Icons.Outlined.ShoppingBag, null)
                    }
                }, label = { Text("Cart") }, colors = colors)
                NavigationBarItem(tab == 2, { tab = 2 }, { Icon(Icons.Outlined.LocalShipping, null) }, label = { Text("Orders") }, colors = colors)
                NavigationBarItem(tab == 3, { tab = 3 }, { Icon(Icons.Outlined.AccountCircle, null) }, label = { Text("Account") }, colors = colors)
            }
        },
    ) { pad ->
        Box(Modifier.padding(pad)) {
            AnimatedContent(tab, transitionSpec = { fadeIn() togetherWith fadeOut() }, label = "tab") { t ->
                when (t) {
                    0 -> HomeTab(nav)
                    1 -> CartTab(nav) { tab = 0 }
                    2 -> OrdersTab()
                    else -> AccountTab(nav)
                }
            }
        }
    }
}

@Composable
private fun HomeTab(nav: NavHostController) {
    var query by rememberSaveable { mutableStateOf("") }
    var category by rememberSaveable { mutableStateOf("") }
    var sort by rememberSaveable { mutableStateOf("") }
    val api = BizzanguApp.store
    val categories = rememberLoad { api.arr("/api/store/categories/").objects().map { it.str("name") to it.str("slug") } }
    val products = rememberLoad(query, category, sort) {
        if (query.isNotEmpty()) kotlinx.coroutines.delay(350)
        val q = URLEncoder.encode(query, "UTF-8")
        api.arr("/api/store/products/?q=$q&category=$category&sort=$sort").objects().map { Product.from(it, api::absolute) }
    }

    LazyVerticalGrid(
        columns = GridCells.Fixed(2), modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 24.dp), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item(span = { GridItemSpan(maxLineSpan) }) {
            Column(Modifier.clip(RoundedCornerShape(bottomStart = 32.dp, bottomEnd = 32.dp)).background(Bz.storeGradient).statusBarsPadding()
                .padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 22.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(38.dp).clip(RoundedCornerShape(12.dp)).background(Bz.skyGradient), contentAlignment = Alignment.Center) {
                        Text("B", color = Color.White, fontWeight = FontWeight.ExtraBold)
                    }
                    Spacer(Modifier.width(10.dp))
                    Column {
                        Text("Bizzangu", color = Color.White, style = MaterialTheme.typography.titleLarge)
                        Text("STORE", color = Bz.Sky, style = MaterialTheme.typography.labelSmall)
                    }
                }
                Spacer(Modifier.height(18.dp))
                Text("Find something you'll love", color = Color.White, style = MaterialTheme.typography.headlineMedium)
                Text("Delivered to your door, tracked all the way.", color = Color.White.copy(alpha = 0.75f))
                Spacer(Modifier.height(14.dp))
                OutlinedTextField(
                    value = query, onValueChange = { query = it }, singleLine = true, placeholder = { Text("Search products") },
                    leadingIcon = { Icon(Icons.Outlined.Search, null) }, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp),
                    colors = OutlinedTextFieldDefaults.colors(focusedContainerColor = Color.White, unfocusedContainerColor = Color.White,
                        unfocusedBorderColor = Color.Transparent, focusedBorderColor = Bz.Sky),
                )
            }
        }
        item(span = { GridItemSpan(maxLineSpan) }) {
            val cats = categories.data ?: emptyList()
            LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { Chip("All", category == "") { category = "" } }
                items(cats) { (name, slug) -> Chip(name, category == slug) { category = slug } }
                item { Spacer(Modifier.width(8.dp)) }
                item { Chip("Lowest price", sort == "price") { sort = if (sort == "price") "" else "price" } }
                item { Chip("Newest", sort == "new") { sort = if (sort == "new") "" else "new" } }
            }
        }
        when (val v = products.value) {
            is com.bizzangu.app.ui.common.Load.Ok -> {
                if (v.value.isEmpty()) item(span = { GridItemSpan(maxLineSpan) }) { EmptyView("No products found", "Try another search or category.") }
                itemsIndexed(v.value, key = { _, p -> p.sku }) { i, p ->
                    Box(Modifier.padding(start = if (i % 2 == 0) 16.dp else 0.dp, end = if (i % 2 == 1) 16.dp else 0.dp)) {
                        FadeIn(i) { ProductCard(p) { nav.navigate(Routes.product(p.sku)) } }
                    }
                }
            }
            else -> item(span = { GridItemSpan(maxLineSpan) }) { Box(Modifier.height(320.dp)) { LoadView(products) {} } }
        }
    }
}

@Composable
private fun Chip(label: String, selected: Boolean, onClick: () -> Unit) {
    FilterChip(selected, onClick, label = { Text(label) }, shape = RoundedCornerShape(50),
        colors = FilterChipDefaults.filterChipColors(selectedContainerColor = Bz.Espresso, selectedLabelColor = Color.White, containerColor = Color.White))
}

@Composable
fun ProductCard(p: Product, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Surface(modifier.fillMaxWidth().clickable(onClick = onClick), shape = RoundedCornerShape(20.dp), color = Color.White, shadowElevation = 1.dp) {
        Column {
            Box {
                AsyncImage(p.image, p.name, contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxWidth().aspectRatio(1f).background(Bz.Cocoa50))
                if (!p.inStock) Pill("Sold out", Bz.Red, Modifier.padding(8.dp))
                else if (p.stockLeft != null) Pill("Only ${p.stockLeft} left", Bz.Orange, Modifier.padding(8.dp))
            }
            Column(Modifier.padding(12.dp)) {
                p.category?.let { Text(it.uppercase(), style = MaterialTheme.typography.labelSmall, color = Bz.Cocoa) }
                Text(p.name, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(money(p.price, p.currency), style = MaterialTheme.typography.titleMedium, color = Bz.Royal)
                    Spacer(Modifier.weight(1f))
                    if (p.rating != null) {
                        Icon(Icons.Filled.Star, null, tint = Color(0xFFF59E0B), modifier = Modifier.size(14.dp))
                        Text(" ${p.rating}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

@Composable
fun OrderSummary(o: org.json.JSONObject) {
    com.bizzangu.app.ui.common.Card {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(o.str("reference"), style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            Pill(o.str("status_label").ifBlank { o.str("status") }, com.bizzangu.app.ui.common.statusColor(o.str("status")))
        }
        Text(com.bizzangu.app.data.niceDate(o.str("placed_at")), color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
        Spacer(Modifier.height(8.dp))
        o.optJSONArray("items")?.objects()?.forEach {
            com.bizzangu.app.ui.common.KeyValue("${it.optInt("quantity")} × ${it.str("title")}", money(it.str("line_total"), o.str("currency")))
        }
        Spacer(Modifier.height(6.dp))
        val cur = o.str("currency")
        if (o.str("discount").toDoubleOrNull()?.let { it > 0 } == true) com.bizzangu.app.ui.common.KeyValue("Discount", "−" + money(o.str("discount"), cur))
        com.bizzangu.app.ui.common.KeyValue("Shipping", money(o.str("shipping"), cur))
        if (o.str("tax").toDoubleOrNull()?.let { it > 0 } == true) com.bizzangu.app.ui.common.KeyValue("Tax", money(o.str("tax"), cur))
        com.bizzangu.app.ui.common.KeyValue("Total", money(o.str("total"), cur), bold = true)
        o.optJSONArray("shipments")?.objects()?.forEach {
            Spacer(Modifier.height(8.dp))
            Surface(color = Bz.Sky100, shape = RoundedCornerShape(12.dp)) {
                Column(Modifier.fillMaxWidth().padding(10.dp)) {
                    Text("${it.str("carrier")} ${it.str("tracking_number")}".trim(), fontWeight = FontWeight.SemiBold)
                    Text(it.str("status"), color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}
