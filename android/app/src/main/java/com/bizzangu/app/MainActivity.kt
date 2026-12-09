package com.bizzangu.app

import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.bizzangu.app.ui.common.BizzanguTheme
import com.bizzangu.app.ui.shop.CheckoutScreen
import com.bizzangu.app.ui.shop.CompleteScreen
import com.bizzangu.app.ui.shop.PaymentScreen
import com.bizzangu.app.ui.shop.ProductScreen
import com.bizzangu.app.ui.shop.SettingsScreen
import com.bizzangu.app.ui.shop.ShopScreen
import com.bizzangu.app.ui.staff.PurchaseDetailScreen
import com.bizzangu.app.ui.staff.StaffHomeScreen
import com.bizzangu.app.ui.staff.StaffLoginScreen
import com.bizzangu.app.ui.staff.StaffOrderScreen

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { BizzanguTheme { AppNav() } }
    }
}

object Routes {
    const val SHOP = "shop"
    const val SETTINGS = "settings"
    const val CHECKOUT = "checkout"
    const val STAFF_LOGIN = "staff_login"
    const val STAFF = "staff"
    fun product(sku: String) = "product/${Uri.encode(sku)}"
    fun pay(ref: String, url: String) = "pay/${Uri.encode(ref)}?url=${Uri.encode(url)}"
    fun complete(ref: String) = "complete/${Uri.encode(ref)}"
    fun staffOrder(id: Int) = "staff_order/$id"
    fun purchase(id: Int) = "po/$id"
}

@Composable
fun AppNav(nav: NavHostController = rememberNavController()) {
    NavHost(
        navController = nav, startDestination = Routes.SHOP,
        enterTransition = { slideInHorizontally(tween(280)) { it / 4 } + fadeIn(tween(280)) },
        exitTransition = { fadeOut(tween(200)) },
        popEnterTransition = { fadeIn(tween(250)) },
        popExitTransition = { slideOutHorizontally(tween(250)) { it / 4 } + fadeOut(tween(250)) },
    ) {
        composable(Routes.SHOP) { ShopScreen(nav) }
        composable(Routes.SETTINGS) { SettingsScreen(nav) }
        composable("product/{sku}", listOf(navArgument("sku") { type = NavType.StringType })) {
            ProductScreen(nav, it.arguments?.getString("sku").orEmpty())
        }
        composable(Routes.CHECKOUT) { CheckoutScreen(nav) }
        composable("pay/{ref}?url={url}", listOf(
            navArgument("ref") { type = NavType.StringType },
            navArgument("url") { type = NavType.StringType; defaultValue = "" },
        )) { PaymentScreen(nav, it.arguments?.getString("ref").orEmpty(), it.arguments?.getString("url").orEmpty()) }
        composable("complete/{ref}", listOf(navArgument("ref") { type = NavType.StringType })) {
            CompleteScreen(nav, it.arguments?.getString("ref").orEmpty())
        }
        composable(Routes.STAFF_LOGIN) { StaffLoginScreen(nav) }
        composable(Routes.STAFF) { StaffHomeScreen(nav) }
        composable("staff_order/{id}", listOf(navArgument("id") { type = NavType.IntType })) {
            StaffOrderScreen(nav, it.arguments?.getInt("id") ?: 0)
        }
        composable("po/{id}", listOf(navArgument("id") { type = NavType.IntType })) {
            PurchaseDetailScreen(nav, it.arguments?.getInt("id") ?: 0)
        }
    }
}
