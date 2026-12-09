package com.bizzangu.app.ui.common

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

// Bizzangu palette: black, royal blue, blue, sky blue, white, brown and dark brown.
object Bz {
    val Ink = Color(0xFF0B0F19)
    val Ink700 = Color(0xFF1C2333)
    val Slate = Color(0xFF64748B)
    val Royal = Color(0xFF2346D8)
    val RoyalDark = Color(0xFF1A33A6)
    val Royal100 = Color(0xFFDCE4FF)
    val Royal50 = Color(0xFFEEF2FF)
    val Azure = Color(0xFF2563EB)
    val Sky = Color(0xFF38BDF8)
    val Sky100 = Color(0xFFE0F2FE)
    val Cocoa = Color(0xFF8B5A2B)
    val Cocoa100 = Color(0xFFF1E4D3)
    val Cocoa50 = Color(0xFFFAF5EE)
    val Espresso = Color(0xFF3B2416)
    val Espresso900 = Color(0xFF24150C)
    val Cloud = Color(0xFFF5F7FB)
    val Green = Color(0xFF16A34A)
    val Orange = Color(0xFFEA580C)
    val Red = Color(0xFFDC2626)

    val opsGradient = Brush.linearGradient(listOf(Ink, RoyalDark, Royal))
    val storeGradient = Brush.linearGradient(listOf(Espresso900, Espresso, Cocoa))
    val skyGradient = Brush.linearGradient(listOf(Royal, Azure, Sky))
}

private val scheme = lightColorScheme(
    primary = Bz.Royal, onPrimary = Color.White, primaryContainer = Bz.Royal100, onPrimaryContainer = Bz.RoyalDark,
    secondary = Bz.Cocoa, onSecondary = Color.White, secondaryContainer = Bz.Cocoa100, onSecondaryContainer = Bz.Espresso,
    tertiary = Bz.Sky, onTertiary = Bz.Ink, tertiaryContainer = Bz.Sky100,
    background = Bz.Cloud, onBackground = Bz.Ink, surface = Color.White, onSurface = Bz.Ink,
    surfaceVariant = Color(0xFFEFF2F8), onSurfaceVariant = Bz.Slate, outline = Color(0xFFD5DBE7), error = Bz.Red,
)

private val type = Typography(
    headlineLarge = TextStyle(fontWeight = FontWeight.ExtraBold, fontSize = 30.sp, lineHeight = 36.sp, letterSpacing = (-0.5).sp),
    headlineMedium = TextStyle(fontWeight = FontWeight.ExtraBold, fontSize = 24.sp, lineHeight = 30.sp, letterSpacing = (-0.3).sp),
    headlineSmall = TextStyle(fontWeight = FontWeight.Bold, fontSize = 20.sp, lineHeight = 26.sp),
    titleLarge = TextStyle(fontWeight = FontWeight.Bold, fontSize = 18.sp, lineHeight = 24.sp),
    titleMedium = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 16.sp, lineHeight = 22.sp),
    titleSmall = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 14.sp, lineHeight = 20.sp),
    bodyLarge = TextStyle(fontSize = 16.sp, lineHeight = 24.sp),
    bodyMedium = TextStyle(fontSize = 14.sp, lineHeight = 20.sp),
    bodySmall = TextStyle(fontSize = 12.sp, lineHeight = 16.sp),
    labelLarge = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 14.sp),
    labelSmall = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 11.sp, letterSpacing = 0.6.sp),
)

private val shapes = Shapes(
    small = RoundedCornerShape(10.dp), medium = RoundedCornerShape(16.dp), large = RoundedCornerShape(24.dp),
)

@Composable
fun BizzanguTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = scheme, typography = type, shapes = shapes, content = content)
}
