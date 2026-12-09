@file:OptIn(ExperimentalMaterial3Api::class)

package com.bizzangu.app.ui.shop

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material3.Checkbox
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import com.bizzangu.app.BizzanguApp
import com.bizzangu.app.Routes
import com.bizzangu.app.data.Cart
import com.bizzangu.app.data.Settings
import com.bizzangu.app.data.jsonOf
import com.bizzangu.app.data.str
import com.bizzangu.app.ui.common.BigButton
import com.bizzangu.app.ui.common.Bz
import com.bizzangu.app.ui.common.Card
import com.bizzangu.app.ui.common.Field
import com.bizzangu.app.ui.common.SectionTitle
import kotlinx.coroutines.launch

@Composable
fun CheckoutScreen(nav: NavHostController) {
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var line1 by remember { mutableStateOf("") }
    var line2 by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("") }
    var region by remember { mutableStateOf("") }
    var postcode by remember { mutableStateOf("") }
    var country by remember { mutableStateOf(CheckoutDraft.country.ifBlank { Settings.country }) }
    var notes by remember { mutableStateOf("") }
    var terms by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    // Pre-fill from the shopper account, if signed in.
    LaunchedEffect(Unit) {
        runCatching { BizzanguApp.store.obj("/api/store/account/me/") }.getOrNull()?.let { me ->
            if (name.isBlank()) name = me.str("name")
            if (email.isBlank()) email = me.str("email")
            if (phone.isBlank()) phone = me.str("phone")
            me.optJSONObject("address")?.let { a ->
                if (line1.isBlank()) line1 = a.str("line1")
                if (line2.isBlank()) line2 = a.str("line2")
                if (city.isBlank()) city = a.str("city")
                if (region.isBlank()) region = a.str("region")
                if (postcode.isBlank()) postcode = a.str("postcode")
                if (country.isBlank()) country = a.str("country")
            }
        }
    }

    Scaffold(
        containerColor = Bz.Cloud,
        topBar = {
            TopAppBar(title = { Text("Checkout") }, navigationIcon = {
                IconButton(onClick = { nav.popBackStack() }) { Icon(Icons.AutoMirrored.Outlined.ArrowBack, "Back") }
            })
        },
    ) { pad ->
        Column(Modifier.padding(pad).imePadding().verticalScroll(rememberScrollState()).padding(16.dp)) {
            Card {
                SectionTitle("Contact")
                Field(name, { name = it }, "Full name")
                Field(email, { email = it }, "Email", keyboard = KeyboardType.Email)
                Field(phone, { phone = it }, "Phone (optional)", keyboard = KeyboardType.Phone)
                SectionTitle("Delivery address")
                Field(line1, { line1 = it }, "Address line 1")
                Field(line2, { line2 = it }, "Address line 2 (optional)")
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Field(city, { city = it }, "City", Modifier.weight(1f))
                    Field(region, { region = it }, "County / region", Modifier.weight(1f))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Field(postcode, { postcode = it }, "Postcode", Modifier.weight(1f))
                    Field(country, { country = it.take(2).uppercase() }, "Country code", Modifier.weight(1f))
                }
                Field(notes, { notes = it }, "Delivery notes (optional)", singleLine = false, minLines = 2)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(terms, { terms = it })
                    Text("I accept the terms and returns policy", style = MaterialTheme.typography.bodyMedium)
                }
            }
            error?.let {
                Spacer(Modifier.height(10.dp))
                Text(it, color = Bz.Red)
            }
            Spacer(Modifier.height(16.dp))
            BigButton("Pay securely", loading = busy, container = Bz.Cocoa) {
                busy = true; error = null
                scope.launch {
                    try {
                        Settings.country = country
                        val r = BizzanguApp.store.postObj("/api/store/checkout/", jsonOf(
                            "items" to Cart.itemsJson(), "name" to name.trim(), "email" to email.trim(), "phone" to phone.trim(),
                            "line1" to line1.trim(), "line2" to line2.trim(), "city" to city.trim(), "region" to region.trim(),
                            "postcode" to postcode.trim(), "country" to country.trim(), "notes" to notes.trim(),
                            "discount_code" to CheckoutDraft.discount.trim(), "accept_terms" to terms,
                        ))
                        val ref = r.str("reference")
                        if (r.optBoolean("simulated")) nav.navigate(Routes.complete(ref))
                        else nav.navigate(Routes.pay(ref, r.str("redirect_url")))
                    } catch (e: Exception) {
                        error = e.message
                    }
                    busy = false
                }
            }
            Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Outlined.Lock, null, tint = Bz.Slate)
                Text("  Card and mobile money payments are handled by Paystack. Bizzangu never sees your card.", color = Bz.Slate, style = MaterialTheme.typography.bodySmall)
            }
        }
    }
}
