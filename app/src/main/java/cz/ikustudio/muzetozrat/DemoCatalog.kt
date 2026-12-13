package cz.ikustudio.muzetozrat

import java.text.Normalizer
import java.util.Locale

internal enum class Species { DOG, CAT }
internal enum class Category { FOOD, PLANT, SUBSTANCE }
internal enum class DemoTone { GREEN, AMBER, RED, GREY }

internal data class DemoItem(
    val id: String,
    val species: Species,
    val category: Category,
    val text: String,
    val englishText: String,
    val tone: DemoTone,
) {
    fun label(useCzech: Boolean): String = if (useCzech) text else englishText
}

internal val demoItems = listOf(
    DemoItem("demo-dog-alpha", Species.DOG, Category.FOOD, "Ukázková potravina Alfa", "Demo food Alpha", DemoTone.GREEN),
    DemoItem("demo-dog-beta", Species.DOG, Category.PLANT, "Ukázková rostlina Beta", "Demo plant Beta", DemoTone.AMBER),
    DemoItem("demo-dog-gamma", Species.DOG, Category.SUBSTANCE, "Ukázková látka Gama", "Demo substance Gamma", DemoTone.RED),
    DemoItem("demo-dog-delta", Species.DOG, Category.FOOD, "Ukázková potravina Delta", "Demo food Delta", DemoTone.GREY),
    DemoItem("demo-cat-alpha", Species.CAT, Category.FOOD, "Ukázková potravina Alfa", "Demo food Alpha", DemoTone.GREY),
    DemoItem("demo-cat-epsilon", Species.CAT, Category.PLANT, "Ukázková rostlina Epsilon", "Demo plant Epsilon", DemoTone.RED),
)

private val marks = Regex("\\p{M}+")
private val spaces = Regex("\\s+")

private fun normalize(input: String) = Normalizer.normalize(input, Normalizer.Form.NFD)
    .replace(marks, "")
    .lowercase(Locale.ROOT)
    .trim()

internal fun searchDemo(items: List<DemoItem>, species: Species, input: String): List<DemoItem> {
    val words = normalize(input).split(spaces).filter(String::isNotEmpty)
    return items.filter { item ->
        item.species == species && words.all { word ->
            word in normalize(item.text) || word in normalize(item.englishText)
        }
    }
}
