package cz.ikustudio.muzetozrat

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import org.junit.Assert.assertFalse
import org.junit.Rule
import org.junit.Test

class PreviewSmokeTest {
    @get:Rule val ui = createAndroidComposeRule<MainActivity>()

    @Test fun demoShowsDifferentColorForTheSameItemAcrossSpecies() {
        fun label(id: Int) = ui.activity.getString(id)
        fun text(id: Int) = ui.onNodeWithText(label(id))
        fun awaitText(value: String) {
            ui.waitUntil(10_000) { ui.onAllNodesWithText(value).fetchSemanticsNodes().isNotEmpty() }
        }
        val alpha = if (label(R.string.species_dog) == "Pes") "Ukázková potravina Alfa" else "Demo food Alpha"
        awaitText(alpha)
        text(R.string.demo_banner).assertIsDisplayed()
        text(R.string.search_label).performTextInput("alfa")
        ui.onNodeWithText(alpha).performClick()
        text(R.string.tone_green).assertIsDisplayed()
        text(R.string.back_to_catalog).performClick()
        text(R.string.species_cat).performClick()
        ui.onNodeWithText(alpha).performClick()
        text(R.string.tone_grey).assertIsDisplayed()
    }

    @Suppress("DEPRECATION")
    @Test fun applicationHasNoInternetPermission() {
        val app = ui.activity
        val pkg = app.packageManager.getPackageInfo(app.packageName, android.content.pm.PackageManager.GET_PERMISSIONS)
        assertFalse(pkg.requestedPermissions.orEmpty().contains(android.Manifest.permission.INTERNET))
    }
}
