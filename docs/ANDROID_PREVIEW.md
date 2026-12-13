# Může to žrát? – první Android ukázka

**Pouze demonstrace, ne doporučení ke krmení.** Šest smyšlených položek pro psa a kočku; čtyři barvy odpovídají výhradně zkušebním stavům rozhraní. APK nemá síťové oprávnění a neobsahuje skutečný katalog ani import dat.

- Kotlin, Jetpack Compose, Room (výhradně interní demonstrační databáze). Čeština a angličtina podle nastavení systému; Android 13+ umožňuje zvolit jazyk aplikace samostatně.
- Offline výběr psa či kočky, hledání v obou názvech, detail s přístupným textovým názvem barvy, vysvětlením, omezením a informací o absenci zdrojů.
- Verze Room 1 je izolovaná ukázka; produkční datová metodika není v této aplikaci implementována a řízený import veterinárně schváleného obsahu není aktivní. Žádné reklamy, platby, telemetrie, účty či aktualizace dat.
- Lokální build: JDK 17, Android SDK 35 a `./gradlew --no-daemon :app:lintDebug :app:testDebugUnitTest :app:assembleDebug`. APK je `app/build/outputs/apk/debug/app-debug.apk`. `:app:connectedDebugAndroidTest` slouží pro zapnuté připojené testovací zařízení nebo emulátor.
- APK z případného pracovního sestavení je debug kontrola, nikoli stabilní verze ani schválení obsahu.
