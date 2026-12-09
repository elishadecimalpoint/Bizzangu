@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.shop

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.automirrored.outlined.KeyboardArrowRight
import androidx.compose.material.icons.outlined.AdminPanelSettings
import androidx.compose.material.icons.outlined.Dns
import androidx.compose.material.icons.outlined.Logout
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.BuildConfig
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Settings
import com.bizzangu.app.data.jsonOf
import com.bizzangu.app.data.objects
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.BigButton
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.data
import com.bizzangu.app.ui.common.Card
import com.bizzangu.app.ui.common.Field
import com.bizzangu.app.ui.common.Load
import com.bizzangu.app.ui.common.SectionTitle
import com.bizzangu.app.ui.common.rememberLoad
import kotlinx.coroutines.launch
import org.json.JSONObject

@Composable
private fun Header(title: String, subtitle: String) {
    Column(Modifier.fillMaxWidth().background(Bz.storeGradient).statusBarsPadding().padding(20.dp)) {
        Text(title, style = MaterialTheme.typography.headlineMedium, color = Color.White)
        Text(subtitle, color = Color.White.copy(alpha = 0.75f))
    }
}

@Composable
fun OrdersTab() {
    var reference by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var tracked by remember { mutableStateOf<JSONObject?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    val mine = rememberLoad { runCatching { BizzanguApp.store.arr("/api/store/account/orders/").objects() }.getOrNull() }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).imePadding()) {
        Header("Your orders", "Track any order with its reference and email")
        Column(Modifier.padding(16.dp)) {
            Card {
                Field(reference, { reference = it.uppercase() }, "Order reference (BZ-…)")
                Field(email, { email = it }, "Email used at checkout", keyboard = KeyboardType.Email)
                Spacer(Modifier.height(8.dp))
                BigButton("Track order", loading = busy, container = Bz.Royal) {
                    busy = true; error = null
                    scope.launch {
                        try {
                            tracked = BizzanguApp.store.postObj("/api/store/track/", jsonOf("reference" to reference.trim(), "email" to email.trim()))
                        } catch (e: Exception) { error = e.message; tracked = null }
                        busy = false
                    }
                }
                error?.let { Text(it, color = Bz.Red, modifier = Modifier.padding(top = 8.dp)) }
            }
            tracked?.let { Spacer(Modifier.height(12.dp)); OrderSummary(it) }
            val list = mine.data
            if (!list.isNullOrEmpty()) {
                SectionTitle("Orders on your account")
                list.forEach { OrderSummary(it); Spacer(Modifier.height(10.dp)) }
            }
        }
    }
}

@Composable
fun AccountTab(nav: NavHostController) {
    val api = BizzanguApp.store
    val me = rememberLoad { runCatching { api.obj("/api/store/account/me/") }.getOrNull() }
    val scope = rememberCoroutineScope()
    var mode by remember { mutableIntStateOf(0) }
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val user = me.data

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).imePadding()) {
        Header(if (user != null) "Hi, ${user.str("name").substringBefore(' ').ifBlank { "there" }}" else "Account",
            if (user != null) user.str("email") else "Sign in to see your orders and check out faster")
        Column(Modifier.padding(16.dp)) {
            if (user == null) {
                Card {
                    SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                        listOf("Sign in", "Create account").forEachIndexed { i, label ->
                            SegmentedButton(mode == i, { mode = i }, SegmentedButtonDefaults.itemShape(i, 2)) { Text(label) }
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                    if (mode == 1) Field(name, { name = it }, "Full name")
                    Field(email, { email = it }, "Email", keyboard = KeyboardType.Email)
                    Field(password, { password = it }, "Password", password = true)
                    error?.let { Text(it, color = Bz.Red, modifier = Modifier.padding(vertical = 6.dp)) }
                    Spacer(Modifier.height(8.dp))
                    BigButton(if (mode == 0) "Sign in" else "Create account", loading = busy, container = Bz.Cocoa) {
                        busy = true; error = null
                        scope.launch {
                            try {
                                if (mode == 0) api.postObj("/api/store/account/login/", jsonOf("email" to email.trim(), "password" to password))
                                else api.postObj("/api/store/account/register/", jsonOf("name" to name.trim(), "email" to email.trim(), "password" to password))
                                password = ""
                                me.reload()
                            } catch (e: Exception) { error = e.message }
                            busy = false
                        }
                    }
                }
            } else {
                Row(Modifier.fillMaxWidth()) {
                    TextButton(onClick = { scope.launch { runCatching { api.post("/api/store/account/logout/") }; api.clearSession(); me.reload() } }) {
                        Icon(Icons.Outlined.Logout, null); Spacer(Modifier.width(6.dp)); Text("Sign out")
                    }
                }
            }
            SectionTitle("More")
            MenuRow(Icons.Outlined.AdminPanelSettings, "Bizzangu staff", "Orders, purchasing and suppliers") { nav.navigate(Routes.STAFF) }
            Spacer(Modifier.height(8.dp))
            MenuRow(Icons.Outlined.Dns, "Server", Settings.storeUrl.removePrefix("https://")) { nav.navigate(Routes.SETTINGS) }
            Spacer(Modifier.height(24.dp))
            Text("Bizzangu ${BuildConfig.VERSION_NAME}", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
        }
    }
}

@Composable
fun MenuRow(icon: ImageVector, title: String, subtitle: String, onClick: () -> Unit) {
    Surface(Modifier.fillMaxWidth().clickable(onClick = onClick), shape = RoundedCornerShape(18.dp), color = Color.White, shadowElevation = 1.dp) {
        Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
            Surface(color = Bz.Royal50, shape = RoundedCornerShape(12.dp)) { Icon(icon, null, tint = Bz.Royal, modifier = Modifier.padding(8.dp).size(22.dp)) }
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text(title, style = MaterialTheme.typography.titleSmall)
                Text(subtitle, color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
            }
            Icon(Icons.AutoMirrored.Outlined.KeyboardArrowRight, null, tint = Bz.Slate)
        }
    }
}

@Composable
fun SettingsScreen(nav: NavHostController) {
    var store by remember { mutableStateOf(Settings.storeUrl) }
    var app by remember { mutableStateOf(Settings.appUrl) }
    var saved by remember { mutableStateOf(false) }
    Scaffold(containerColor = Bz.Cloud, topBar = {
        TopAppBar(title = { Text("Server") }, navigationIcon = { IconButton(onClick = { nav.popBackStack() }) { Icon(Icons.AutoMirrored.Outlined.ArrowBack, "Back") } })
    }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Card {
                Text("Where the app connects. Use your live addresses, or http://10.0.2.2:3000 to test against a computer from the Android emulator.",
                    color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
                Spacer(Modifier.height(8.dp))
                Field(store, { store = it; saved = false }, "Store address", keyboard = KeyboardType.Uri)
                Field(app, { app = it; saved = false }, "Operations address", keyboard = KeyboardType.Uri)
            }
            BigButton(if (saved) "Saved" else "Save") {
                Settings.storeUrl = store; Settings.appUrl = app
                BizzanguApp.store.clearSession(); BizzanguApp.staff.clearSession()
                saved = true
            }
            TextButton(onClick = { store = BuildConfig.STORE_URL; app = BuildConfig.APP_URL; saved = false }) { Text("Reset to defaults") }
        }
    }
}

