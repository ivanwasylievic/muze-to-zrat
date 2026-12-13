package cz.ikustudio.muzetozrat

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.withTransaction

@Entity(tableName = "demo_item")
internal data class DemoItemRow(
    @PrimaryKey val id: String,
    val species: String,
    val category: String,
    val labelCs: String,
    val labelEn: String,
    val tone: String,
)

@Dao
internal interface DemoDao {
    @Query("SELECT * FROM demo_item ORDER BY id")
    suspend fun rows(): List<DemoItemRow>

    @Insert
    suspend fun insert(items: List<DemoItemRow>)
}

// This file and database intentionally expose no importer or production data source.
@Database(entities = [DemoItemRow::class], version = 1, exportSchema = false)
internal abstract class DemoDatabase : RoomDatabase() {
    abstract fun demoDao(): DemoDao

    companion object {
        @Volatile private var instance: DemoDatabase? = null

        fun get(context: Context): DemoDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(
                context.applicationContext, DemoDatabase::class.java, "synthetic-catalog.db",
            ).build().also { instance = it }
        }
    }
}

internal suspend fun DemoDatabase.loadDemo(): List<DemoItem> = withTransaction {
    val dao = demoDao()
    val bundled = demoItems.associateBy { it.id }
    var rows = dao.rows()
    if (rows.isEmpty()) {
        dao.insert(demoItems.map { item ->
            DemoItemRow(
                item.id, item.species.name, item.category.name, item.text, item.englishText,
                item.tone.name,
            )
        })
        rows = dao.rows()
    }
    // Closed allowlist: this preview may display only exact bundled fixtures.
    rows.mapNotNull { row ->
        val item = bundled[row.id] ?: return@mapNotNull null
        item.takeIf {
            row.species == item.species.name && row.category == item.category.name &&
                row.labelCs == item.text && row.labelEn == item.englishText && row.tone == item.tone.name
        }
    }
}
