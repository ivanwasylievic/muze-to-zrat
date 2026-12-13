package cz.ikustudio.muzetozrat

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.core.os.ConfigurationCompat
import kotlinx.coroutines.CancellationException

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                val state by produceState<CatalogState>(CatalogState.Loading) {
                    value = try {
                        CatalogState.Loaded(DemoDatabase.get(applicationContext).loadDemo())
                    } catch (e: CancellationException) {
                        throw e
                    } catch (_: Exception) {
                        CatalogState.Failed
                    }
                }
                CatalogApp(state)
            }
        }
    }
}

private sealed interface CatalogState {
    data object Loading : CatalogState
    data object Failed : CatalogState
    data class Loaded(val items: List<DemoItem>) : CatalogState
}

@Composable
private fun CatalogApp(state: CatalogState) {
    val useCzech = ConfigurationCompat.getLocales(LocalConfiguration.current)[0]?.language == "cs"
    var speciesName by rememberSaveable { mutableStateOf(Species.DOG.name) }
    var search by rememberSaveable { mutableStateOf("") }
    var openedId by rememberSaveable { mutableStateOf<String?>(null) }
    val species = Species.valueOf(speciesName)
    val rows = (state as? CatalogState.Loaded)?.items.orEmpty()
    val opened = rows.firstOrNull { it.id == openedId && it.species == species }
    BackHandler(enabled = opened != null) { openedId = null }

    Scaffold { outerPadding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(outerPadding).padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Column(modifier = Modifier.padding(top = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(stringResource(R.string.app_name), style = MaterialTheme.typography.headlineMedium)
                    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.tertiaryContainer)) {
                        Text(
                            stringResource(R.string.demo_banner),
                            modifier = Modifier.padding(12.dp),
                            color = MaterialTheme.colorScheme.onTertiaryContainer,
                        )
                    }
                }
            }
            if (opened != null) {
                item {
                    TextButton(onClick = { openedId = null }) { Text(stringResource(R.string.back_to_catalog)) }
                    DemoDetail(opened, useCzech)
                }
            } else {
                item {
                    Text(stringResource(R.string.species_label), style = MaterialTheme.typography.titleMedium)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Species.entries.forEach { option ->
                            FilterChip(
                                selected = option == species,
                                onClick = {
                                    if (speciesName != option.name) {
                                        openedId = null
                                        speciesName = option.name
                                    }
                                },
                                label = { Text(stringResource(speciesResource(option))) },
                            )
                        }
                    }
                    OutlinedTextField(
                        value = search, onValueChange = { search = it },
                        label = { Text(stringResource(R.string.search_label)) },
                        singleLine = true, modifier = Modifier.fillMaxWidth(),
                    )
                }
                when (state) {
                    CatalogState.Loading -> item { Text(stringResource(R.string.loading)) }
                    CatalogState.Failed -> item { Text(stringResource(R.string.load_error)) }
                    is CatalogState.Loaded -> {
                        val filtered = searchDemo(rows, species, search)
                        if (filtered.isEmpty()) {
                            item { Text(stringResource(R.string.no_results)) }
                        }
                        items(filtered, key = DemoItem::id) { item ->
                            Card(onClick = { openedId = item.id }, modifier = Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Text(item.label(useCzech), style = MaterialTheme.typography.titleMedium)
                                    Text(stringResource(categoryResource(item.category)))
                                }
                            }
                        }
                    }
                }
            }
            item { Text(stringResource(R.string.preview_footer), modifier = Modifier.padding(bottom = 16.dp)) }
        }
    }
}

private fun speciesResource(species: Species): Int = when (species) {
    Species.DOG -> R.string.species_dog
    Species.CAT -> R.string.species_cat
}

private fun categoryResource(category: Category): Int = when (category) {
    Category.FOOD -> R.string.category_food
    Category.PLANT -> R.string.category_plant
    Category.SUBSTANCE -> R.string.category_substance
}

@Composable
private fun DemoDetail(item: DemoItem, useCzech: Boolean) {
    val (label, surface) = when (item.tone) {
        DemoTone.GREEN -> R.string.tone_green to Color(0xFFD8EEDC)
        DemoTone.AMBER -> R.string.tone_amber to Color(0xFFFFE6B9)
        DemoTone.RED -> R.string.tone_red to Color(0xFFF9DAD9)
        DemoTone.GREY -> R.string.tone_grey to Color(0xFFE2E5E8)
    }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(item.label(useCzech), style = MaterialTheme.typography.headlineSmall)
        Text(stringResource(speciesResource(item.species)) + " • " + stringResource(categoryResource(item.category)))
        Card(colors = CardDefaults.cardColors(containerColor = surface, contentColor = Color(0xFF182020))) {
            Text(stringResource(label), modifier = Modifier.padding(12.dp), style = MaterialTheme.typography.titleMedium)
        }
        DetailSection(R.string.explanation_title, R.string.explanation_demo)
        DetailSection(R.string.limits_title, R.string.limits_demo)
        DetailSection(R.string.sources_title, R.string.sources_demo)
    }
}

@Composable
private fun DetailSection(title: Int, description: Int) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(stringResource(title), style = MaterialTheme.typography.titleMedium)
        Text(stringResource(description))
    }
}
