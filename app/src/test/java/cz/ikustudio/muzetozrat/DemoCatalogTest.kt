package cz.ikustudio.muzetozrat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DemoCatalogTest {
    @Test fun noQueryReturnsOnlyChosenSpecies() {
        assertEquals(4, searchDemo(demoItems, Species.DOG, "").size)
        assertEquals(2, searchDemo(demoItems, Species.CAT, "").size)
    }
    @Test fun searchesBothLanguagesCaseAndAccentInsensitively() {
        assertEquals(listOf("demo-dog-beta"), searchDemo(demoItems, Species.DOG, " UKAZKOVA    BETA ").map { it.id })
        assertEquals(listOf("demo-dog-gamma"), searchDemo(demoItems, Species.DOG, "Gamma Substance").map { it.id })
    }
    @Test fun speciesDoesNotInheritAnIdenticallyNamedResult() {
        assertEquals(DemoTone.GREEN, searchDemo(demoItems, Species.DOG, "Alpha").single().tone)
        assertEquals(DemoTone.GREY, searchDemo(demoItems, Species.CAT, "Alpha").single().tone)
        assertTrue(searchDemo(demoItems, Species.CAT, "Beta").isEmpty())
    }
    @Test fun fixturesUseStableDemoIdsAndAllFourTones() {
        assertEquals(demoItems.size, demoItems.map { it.id }.toSet().size)
        assertTrue(demoItems.all { it.id.startsWith("demo-") })
        assertEquals(DemoTone.entries.toSet(), demoItems.map { it.tone }.toSet())
    }
}
