package com.bizzangu.app.ui.staff

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Settings
import com.bizzangu.app.data.jsonOf
import com.bizzangu.app.ui.common.BigButton
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.Card
import com.bizzangu.app.ui.common.Field
import kotlinx.coroutines.launch

@Composable
fun StaffLoginScreen(nav: NavHostController) {
    var username by remember { mutableStateOf(Settings.staffUser) }
    var password by remember { mutableStateOf("") }
    var code by remember { mutableStateOf("") }
    var needsCode by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    val api = BizzanguApp.staff

    Box(Modifier.fillMaxSize().background(Bz.opsGradient)) {
        Column(Modifier.fillMaxSize().statusBarsPadding().imePadding().verticalScroll(rememberScrollState()).padding(20.dp)) {
            IconButton(onClick = { nav.popBackStack(Routes.SHOP, false) }) { Icon(Icons.AutoMirrored.Outlined.ArrowBack, "Back", tint = Color.White) }
            Spacer(Modifier.height(24.dp))
            Box(Modifier.size(56.dp).clip(RoundedCornerShape(18.dp)).background(Bz.skyGradient), contentAlignment = Alignment.Center) {
                Text("B", color = Color.White, fontWeight = FontWeight.ExtraBold, style = MaterialTheme.typography.headlineSmall)
            }
            Spacer(Modifier.height(16.dp))
            Text("Bizzangu Operations", style = MaterialTheme.typography.headlineLarge, color = Color.White)
            Text("Staff and client sign-in", color = Bz.Sky)
            Spacer(Modifier.height(28.dp))
            Card {
                if (!needsCode) {
                    Field(username, { username = it }, "Username")
                    Field(password, { password = it }, "Password", password = true)
                } else {
                    Text("Enter the 6-digit code from your authenticator app, or a recovery code.", color = Bz.Slate)
                    Field(code, { code = it.trim() }, "Authentication code", keyboard = KeyboardType.Number)
                }
                error?.let { Text(it, color = Bz.Red, modifier = Modifier.padding(vertical = 6.dp)) }
                Spacer(Modifier.height(10.dp))
                BigButton(if (needsCode) "Verify" else "Sign in", loading = busy) {
                    busy = true; error = null
                    scope.launch {
                        try {
                            if (!needsCode) {
                                api.clearSession()
                                val r = api.postObj("/api/auth/login/", jsonOf("username" to username.trim(), "password" to password))
                                Settings.staffUser = username.trim()
                                if (r.optBoolean("two_factor_required")) needsCode = true
                                else nav.navigate(Routes.STAFF) { popUpTo(Routes.STAFF_LOGIN) { inclusive = true } }
                            } else {
                                api.postObj("/api/auth/login/verify/", jsonOf("code" to code))
                                nav.navigate(Routes.STAFF) { popUpTo(Routes.STAFF_LOGIN) { inclusive = true } }
                            }
                        } catch (e: Exception) {
                            error = e.message
                        }
                        busy = false
                    }
                }
            }
            Spacer(Modifier.height(16.dp))
            Text("Connected to ${Settings.appUrl.removePrefix("https://")}", color = Color.White.copy(alpha = 0.6f), style = MaterialTheme.typography.bodySmall)
        }
    }
}
