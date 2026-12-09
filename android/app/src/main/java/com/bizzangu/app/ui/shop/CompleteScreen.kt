package com.bizzangu.app.ui.shop

import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Check
import androidx.compose.material.icons.outlined.HourglassTop
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.navigation.NavHostController
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Cart
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.BigButton
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.LoadView
import com.bizzangu.app.ui.common.rememberLoad

@Composable
fun CompleteScreen(nav: NavHostController, reference: String) {
    val state = rememberLoad(reference) { BizzanguApp.store.obj("/api/store/checkout/verify/?reference=${android.net.Uri.encode(reference)}") }
    Scaffold(containerColor = Bz.Cloud) { pad ->
        LoadView(state, Modifier.padding(pad)) { o ->
            val paid = o.str("status") !in listOf("pending", "payment_pending", "cancelled")
            LaunchedEffect(paid) { if (paid) Cart.clear() }
            var shown by remember { mutableStateOf(false) }
            LaunchedEffect(Unit) { shown = true }
            val scale by animateFloatAsState(if (shown) 1f else 0.3f, spring(Spring.DampingRatioMediumBouncy), label = "s")
            Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
                Column(Modifier.fillMaxWidth().background(if (paid) Bz.skyGradient else Bz.storeGradient).statusBarsPadding().padding(28.dp),
                    horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(Modifier.size(84.dp).scale(scale).clip(CircleShape).background(Color.White), contentAlignment = Alignment.Center) {
                        Icon(if (paid) Icons.Outlined.Check else Icons.Outlined.HourglassTop, null, tint = if (paid) Bz.Green else Bz.Cocoa, modifier = Modifier.size(48.dp))
                    }
                    Spacer(Modifier.height(14.dp))
                    Text(if (paid) "Thank you — order confirmed!" else "Waiting for payment", style = MaterialTheme.typography.headlineSmall, color = Color.White, textAlign = TextAlign.Center)
                    Text(if (paid) "We've emailed your receipt. We'll email tracking as soon as it ships."
                         else "If you completed payment, tap ‘Check payment again’ in a moment. Otherwise you can try again from your cart.",
                        color = Color.White.copy(alpha = 0.85f), textAlign = TextAlign.Center)
                }
                Column(Modifier.padding(16.dp)) {
                    OrderSummary(o)
                    Spacer(Modifier.height(16.dp))
                    if (!paid) OutlinedButton(onClick = { state.reload() }, modifier = Modifier.fillMaxWidth()) { Text("Check payment again") }
                    Spacer(Modifier.height(8.dp))
                    BigButton("Continue shopping", container = Bz.Cocoa) { nav.navigate(Routes.SHOP) { popUpTo(Routes.SHOP) { inclusive = true } } }
                }
            }
        }
    }
}
