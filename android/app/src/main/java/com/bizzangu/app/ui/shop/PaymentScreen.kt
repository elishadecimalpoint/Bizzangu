@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.shop

import android.annotation.SuppressLint
import android.net.Uri
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.viewinterop.AndroidView
import androidx.navigation.NavHostController
import com.bizzangu.app.Routes
import com.bizzangu.app.ui.common.Bz

/** Shows Paystack's checkout page and catches the redirect back to the store. */
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun PaymentScreen(nav: NavHostController, reference: String, url: String) {
    var loading by remember { mutableStateOf(true) }
    var done by remember { mutableStateOf(false) }

    fun finish(target: String): Boolean {
        val uri = Uri.parse(target)
        if (uri.path?.contains("/checkout/complete") == true && !done) {
            done = true
            val ref = uri.getQueryParameter("reference") ?: uri.getQueryParameter("trxref") ?: reference
            nav.navigate(Routes.complete(ref)) { popUpTo(Routes.CHECKOUT) { inclusive = true } }
            return true
        }
        return false
    }

    Scaffold(topBar = {
        TopAppBar(title = { Text("Secure payment") }, navigationIcon = {
            IconButton(onClick = { nav.navigate(Routes.complete(reference)) { popUpTo(Routes.CHECKOUT) { inclusive = true } } }) {
                Icon(Icons.Outlined.Close, "Close")
            }
        })
    }) { pad ->
        Box(Modifier.padding(pad).fillMaxSize()) {
            AndroidView(modifier = Modifier.fillMaxSize(), factory = { ctx ->
                WebView(ctx).apply {
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.allowFileAccess = false
                    settings.allowContentAccess = false
                    settings.javaScriptCanOpenWindowsAutomatically = false
                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                            val target = request.url
                            if (finish(target.toString())) return true
                            // Only secure web pages may load inside the payment screen.
                            return target.scheme != "https"
                        }

                        override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                            loading = true
                            if (finish(url)) view.stopLoading()
                        }

                        override fun onPageFinished(view: WebView, url: String) {
                            loading = false
                        }
                    }
                    loadUrl(url)
                }
            })
            if (loading) LinearProgressIndicator(Modifier.fillMaxWidth(), color = Bz.Sky)
        }
    }
}
