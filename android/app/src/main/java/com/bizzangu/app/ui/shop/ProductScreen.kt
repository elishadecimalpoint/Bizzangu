@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.shop

import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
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
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.LocalShipping
import androidx.compose.material.icons.outlined.Remove
import androidx.compose.material.icons.outlined.ShoppingBag
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.IconButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.navigation.NavHostController
import coil.compose.AsyncImage
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Cart
import com.bizzangu.app.data.Product
import com.bizzangu.app.data.money
import com.bizzangu.app.ui.common.BigButton
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.LoadView
import com.bizzangu.app.ui.common.Pill
import com.bizzangu.app.ui.common.SectionTitle
import com.bizzangu.app.ui.common.rememberLoad
import kotlinx.coroutines.launch

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ProductScreen(nav: NavHostController, sku: String) {
    val api = BizzanguApp.store
    val state = rememberLoad(sku) { Product.from(api.obj("/api/store/products/${android.net.Uri.encode(sku)}/"), api::absolute) }
    val snack = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    var qty by remember { mutableIntStateOf(1) }

    Scaffold(containerColor = Color.White, snackbarHost = { SnackbarHost(snack) }) { pad ->
        LoadView(state, Modifier.padding(pad)) { p ->
            Box(Modifier.fillMaxSize()) {
                Column(Modifier.verticalScroll(rememberScrollState()).padding(bottom = 110.dp)) {
                    val pics = p.images.ifEmpty { listOfNotNull(p.image) }
                    val pager = rememberPagerState { pics.size.coerceAtLeast(1) }
                    Box {
                        HorizontalPager(pager, Modifier.fillMaxWidth().aspectRatio(1f).background(Bz.Cocoa50)) { page ->
                            AsyncImage(pics.getOrNull(page), p.name, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                        }
                        if (pics.size > 1) Row(Modifier.align(Alignment.BottomCenter).padding(12.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            repeat(pics.size) { i ->
                                Box(Modifier.size(if (i == pager.currentPage) 18.dp else 7.dp, 7.dp).clip(CircleShape)
                                    .background(if (i == pager.currentPage) Bz.Sky else Color.White.copy(alpha = 0.7f)).animateContentSize())
                            }
                        }
                        IconButton(onClick = { nav.popBackStack() }, modifier = Modifier.statusBarsPadding().padding(8.dp),
                            colors = IconButtonDefaults.iconButtonColors(containerColor = Color.White.copy(alpha = 0.9f))) {
                            Icon(Icons.AutoMirrored.Outlined.ArrowBack, "Back")
                        }
                    }
                    Column(Modifier.padding(20.dp)) {
                        p.category?.let { Text(it.uppercase(), style = MaterialTheme.typography.labelSmall, color = Bz.Cocoa) }
                        Text(p.name, style = MaterialTheme.typography.headlineSmall)
                        Spacer(Modifier.height(6.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(money(p.price, p.currency), style = MaterialTheme.typography.headlineMedium, color = Bz.Royal)
                            Spacer(Modifier.width(12.dp))
                            if (p.rating != null) {
                                Icon(Icons.Filled.Star, null, tint = Color(0xFFF59E0B), modifier = Modifier.size(18.dp))
                                Text(" ${p.rating} (${p.reviewCount})", color = Bz.Slate)
                            }
                        }
                        Spacer(Modifier.height(10.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            if (!p.inStock) Pill("Sold out", Bz.Red) else Pill("In stock", Bz.Green)
                            p.stockLeft?.let { Pill("Only $it left", Bz.Orange) }
                            if (p.isDemo) Pill("Demo", Bz.Slate)
                        }
                        if (p.delivery.isNotBlank()) {
                            Spacer(Modifier.height(14.dp))
                            Surface(color = Bz.Sky100, shape = RoundedCornerShape(14.dp)) {
                                Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Icon(Icons.Outlined.LocalShipping, null, tint = Bz.Royal)
                                    Spacer(Modifier.width(10.dp))
                                    Text("Delivery in ${p.delivery}, tracked to your door")
                                }
                            }
                        }
                        if (p.description.isNotBlank()) {
                            SectionTitle("About this item")
                            Text(p.description, color = Bz.Ink700)
                        }
                        if (p.specifications.isNotEmpty()) {
                            SectionTitle("Specifications")
                            p.specifications.forEach { (k, v) -> com.bizzangu.app.ui.common.KeyValue(k, v) }
                        }
                    }
                    if (p.related.isNotEmpty()) {
                        SectionTitle("You may also like", Modifier.padding(horizontal = 20.dp))
                        LazyRow(contentPadding = PaddingValues(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            items(p.related) { r -> ProductCard(r, Modifier.width(170.dp)) { nav.navigate(Routes.product(r.sku)) } }
                        }
                    }
                }
                Surface(Modifier.align(Alignment.BottomCenter).fillMaxWidth(), shadowElevation = 12.dp, color = Color.White) {
                    Row(Modifier.navigationBarsPadding().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                        FilledTonalIconButton(onClick = { if (qty > 1) qty-- }) { Icon(Icons.Outlined.Remove, "Less") }
                        Text("$qty", style = MaterialTheme.typography.titleLarge, modifier = Modifier.padding(horizontal = 10.dp))
                        FilledTonalIconButton(onClick = { if (qty < Cart.MAX_QTY) qty++ }) { Icon(Icons.Outlined.Add, "More") }
                        Spacer(Modifier.width(12.dp))
                        BigButton(if (p.inStock) "Add to cart" else "Sold out", Modifier.weight(1f), enabled = p.inStock, container = Bz.Cocoa) {
                            Cart.add(p, qty)
                            scope.launch { snack.showSnackbar("Added to your cart") }
                        }
                    }
                }
            }
        }
    }
}
