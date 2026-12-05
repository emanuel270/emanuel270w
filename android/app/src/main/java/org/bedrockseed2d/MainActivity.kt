package org.bedrockseed2d

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.os.Bundle
import android.view.Gravity
import android.view.MotionEvent
import android.view.ScaleGestureDetector
import android.view.View
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import java.util.concurrent.Executors
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min

private data class StructureOption(
    val id: Int,
    val name: String,
    val glyph: String,
    val minimumVersion: String = "1.18.0",
)
private data class BiomeOption(
    val id: Int,
    val name: String,
    val minimumVersion: String = "1.18.0",
)
private data class StructurePoint(val id: Int, val name: String, val x: Int, val z: Int)
private data class SeedResult(val seed: Long, val biome: Int, val structures: List<StructurePoint>)
private data class SearchContext(
    val version: String,
    val centerX: Int,
    val centerZ: Int,
    val radius: Int,
)

class MainActivity : Activity() {
    private external fun nativeScan(
        firstSeed: Long,
        count: Int,
        centerX: Int,
        centerZ: Int,
        radius: Int,
        biomeScale: Int,
        version: String,
        biomeIds: IntArray,
        structureIds: IntArray,
    ): LongArray

    private external fun nativeBiomeMap(
        seed: Long,
        version: String,
        centerX: Int,
        centerZ: Int,
        radius: Int,
        resolution: Int,
    ): IntArray

    private val worker = Executors.newSingleThreadExecutor()
    private val supportedVersions =
        listOf("1.18.0", "1.19.0", "1.20.0", "1.21.0", "1.21.50", "1.21.60")
    private val structures = listOf(
        StructureOption(1, "Templo del desierto", "D"),
        StructureOption(2, "Templo de la jungla", "J"),
        StructureOption(3, "Cabaña del pantano", "H"),
        StructureOption(4, "Iglú", "I"),
        StructureOption(5, "Aldea", "V"),
        StructureOption(6, "Ruinas oceánicas", "R"),
        StructureOption(7, "Naufragio", "S"),
        StructureOption(8, "Monumento oceánico", "M"),
        StructureOption(9, "Mansión del bosque", "W"),
        StructureOption(10, "Puesto de saqueadores", "P"),
        StructureOption(11, "Portal en ruinas", "O"),
        StructureOption(13, "Ciudad antigua", "A", "1.19.0"),
        StructureOption(18, "Fortaleza", "F"),
        StructureOption(22, "Fortaleza del Nether", "N"),
        StructureOption(23, "Bastión", "B"),
        StructureOption(24, "Ciudad del End", "E"),
        StructureOption(27, "Ruinas del sendero", "T", "1.20.0"),
        StructureOption(28, "Cámaras de prueba", "C", "1.21.0"),
    )
    private val biomes = listOf(
        BiomeOption(0, "Océano"),
        BiomeOption(1, "Llanuras"),
        BiomeOption(2, "Desierto"),
        BiomeOption(3, "Colinas ventosas"),
        BiomeOption(4, "Bosque"),
        BiomeOption(5, "Taiga"),
        BiomeOption(6, "Pantano"),
        BiomeOption(7, "Río"),
        BiomeOption(8, "Nether"),
        BiomeOption(9, "El End"),
        BiomeOption(12, "Llanuras nevadas"),
        BiomeOption(14, "Campos de setas"),
        BiomeOption(16, "Playa"),
        BiomeOption(21, "Jungla"),
        BiomeOption(23, "Jungla dispersa"),
        BiomeOption(24, "Océano profundo"),
        BiomeOption(27, "Bosque de abedules"),
        BiomeOption(29, "Bosque oscuro"),
        BiomeOption(35, "Sabana"),
        BiomeOption(37, "Badlands"),
        BiomeOption(44, "Océano cálido"),
        BiomeOption(45, "Océano templado"),
        BiomeOption(46, "Océano frío"),
        BiomeOption(50, "Océano helado profundo"),
        BiomeOption(170, "Valle de almas"),
        BiomeOption(171, "Bosque carmesí"),
        BiomeOption(172, "Bosque distorsionado"),
        BiomeOption(173, "Deltas de basalto"),
        BiomeOption(174, "Cuevas de estalactitas"),
        BiomeOption(175, "Cuevas frondosas"),
        BiomeOption(177, "Pradera"),
        BiomeOption(178, "Arboleda"),
        BiomeOption(179, "Laderas nevadas"),
        BiomeOption(180, "Picos escarpados"),
        BiomeOption(181, "Picos helados"),
        BiomeOption(182, "Picos pedregosos"),
        BiomeOption(183, "Oscuridad profunda", "1.19.0"),
        BiomeOption(184, "Pantano de manglares", "1.19.0"),
        BiomeOption(185, "Arboleda de cerezos", "1.20.0"),
        BiomeOption(186, "Jardín pálido", "1.21.50"),
    )
    private val selectedStructures = linkedSetOf(5)
    private val selectedBiomes = linkedSetOf<Int>()
    private val results = mutableListOf<SeedResult>()

    private lateinit var root: LinearLayout
    private lateinit var versionSpinner: Spinner
    private lateinit var seedInput: EditText
    private lateinit var countInput: EditText
    private lateinit var radiusInput: EditText
    private lateinit var centerXInput: EditText
    private lateinit var centerZInput: EditText
    private lateinit var structureButton: Button
    private lateinit var biomeButton: Button
    private lateinit var searchButton: Button
    private lateinit var status: TextView
    private lateinit var resultsBox: LinearLayout
    private lateinit var mapView: BiomeMapView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            System.loadLibrary("seedfinder_android")
        } catch (error: UnsatisfiedLinkError) {
            AlertDialog.Builder(this)
                .setTitle("No se pudo iniciar el motor nativo")
                .setMessage(error.message ?: "Android no pudo cargar las bibliotecas de la aplicación.")
                .setPositiveButton("Cerrar", null)
                .show()
            return
        }
        window.statusBarColor = Color.rgb(13, 20, 33)
        window.navigationBarColor = Color.rgb(13, 20, 33)
        buildUi()
    }

    private fun buildUi() {
        val scroll = ScrollView(this).apply { setBackgroundColor(Color.rgb(13, 20, 33)) }
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(20))
            setBackgroundColor(Color.rgb(13, 20, 33))
        }
        scroll.addView(root)
        setContentView(scroll)

        text("BedrockSeed2D", 25f, Color.WHITE, bold = true)
        text("Buscador local Bedrock · biomas y estructuras", 13f, 0xff9aaec3.toInt())

        versionSpinner = Spinner(this)
        fieldLabel("Versión Bedrock")
        root.addView(versionSpinner)
        updateVersions()
        versionSpinner.onItemSelectedListener = SimpleSelectionListener {
            updateStructureAvailability()
        }

        seedInput = edit("0", "Seed inicial")
        countInput = edit("10000", "Seeds (máx. 100.000)")
        radiusInput = edit("300", "Radio en bloques (máx. 4.096)")
        centerXInput = edit("0", "Centro X")
        centerZInput = edit("0", "Centro Z")

        structureButton = button("")
        structureButton.setOnClickListener { selectStructures() }
        root.addView(structureButton)
        updateStructureLabel()
        biomeButton = button("")
        biomeButton.setOnClickListener { selectBiomes() }
        root.addView(biomeButton)
        updateBiomeLabel()

        searchButton = button("Buscar seeds")
        searchButton.setBackgroundColor(0xff35d399.toInt())
        searchButton.setTextColor(0xff071a15.toInt())
        searchButton.setOnClickListener { startSearch() }
        root.addView(searchButton)

        status = text("Selecciona filtros y ejecuta una búsqueda.", 13f, 0xffaebdd0.toInt())
        status.setPadding(0, dp(10), 0, dp(8))
        root.addView(status)
        mapView = BiomeMapView(this)
        root.addView(mapView, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, dp(320),
        ))
        resultsBox = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        root.addView(resultsBox)

        val licensesButton = button("Licencias y avisos")
        licensesButton.setOnClickListener { showLicenses() }
        root.addView(licensesButton)

        text(
            "Las estructuras son candidatos del motor, " +
                "no garantizan bloques ni edificios interiores.",
            12f,
            0xff91a2b8.toInt(),
        ).setPadding(0, dp(12), 0, 0)
    }

    private fun updateVersions() {
        val previous = versionSpinner.selectedItem?.toString()
        versionSpinner.adapter = ArrayAdapter(
            this,
            android.R.layout.simple_spinner_dropdown_item,
            supportedVersions,
        )
        val selected = previous?.let(supportedVersions::indexOf)?.takeIf { it >= 0 }
            ?: supportedVersions.lastIndex
        versionSpinner.setSelection(selected)
    }

    private fun selectStructures() {
        val available = availableStructures()
        val checked = available.map { selectedStructures.contains(it.id) }.toBooleanArray()
        AlertDialog.Builder(this)
            .setTitle("Estructuras (marcador por tipo)")
            .setMultiChoiceItems(
                available.map { "[${it.glyph}] ${it.name}" }.toTypedArray(),
                checked,
            ) { _, index, value ->
                if (value) selectedStructures.add(available[index].id)
                else selectedStructures.remove(available[index].id)
                updateStructureLabel()
            }
            .setPositiveButton("Listo", null)
            .show()
    }

    private fun selectBiomes() {
        val available = availableBiomes()
        val checked = available.map { it.id in selectedBiomes }.toBooleanArray()
        AlertDialog.Builder(this)
            .setTitle("Biomas (coincide con cualquiera)")
            .setMultiChoiceItems(
                available.map { it.name }.toTypedArray(),
                checked,
            ) { _, index, value ->
                if (value) selectedBiomes.add(available[index].id)
                else selectedBiomes.remove(available[index].id)
                updateBiomeLabel()
            }
            .setPositiveButton("Listo", null)
            .show()
    }

    private fun updateStructureLabel() {
        val names = structures.filter { it.id in selectedStructures }.joinToString { it.name }
        structureButton.text = "Estructuras: ${names.ifEmpty { "ninguna" }}"
    }

    private fun availableStructures(): List<StructureOption> {
        val version = versionSpinner.selectedItem?.toString() ?: return emptyList()
        val versionIndex = supportedVersions.indexOf(version)
        return structures.filter { option ->
            versionIndex >= supportedVersions.indexOf(option.minimumVersion)
        }
    }

    private fun updateStructureAvailability() {
        val availableIds = availableStructures().mapTo(mutableSetOf()) { it.id }
        selectedStructures.retainAll(availableIds)
        val availableBiomeIds = availableBiomes().mapTo(mutableSetOf()) { it.id }
        selectedBiomes.retainAll(availableBiomeIds)
        updateStructureLabel()
        updateBiomeLabel()
    }

    private fun availableBiomes(): List<BiomeOption> {
        val version = versionSpinner.selectedItem?.toString() ?: return emptyList()
        val versionIndex = supportedVersions.indexOf(version)
        return biomes.filter { option ->
            versionIndex >= supportedVersions.indexOf(option.minimumVersion)
        }
    }

    private fun showLicenses() {
        val license = assets.open("LICENSE").bufferedReader().use { it.readText() }
        val notices = assets.open("THIRD_PARTY_NOTICES.md").bufferedReader().use { it.readText() }
        AlertDialog.Builder(this)
            .setTitle("Licencias")
            .setMessage("$license\n\n$notices")
            .setPositiveButton("Cerrar", null)
            .show()
    }

    private fun updateBiomeLabel() {
        val names = biomes.filter { it.id in selectedBiomes }.joinToString { it.name }
        biomeButton.text = "Biomas: ${names.ifEmpty { "ninguno" }}"
    }

    private fun startSearch() {
        val firstSeed: Long
        val count: Int
        val radius: Int
        val centerX: Int
        val centerZ: Int
        try {
            firstSeed = parseSeed(seedInput.text.toString())
            count = countInput.text.toString().trim().toInt()
            radius = radiusInput.text.toString().trim().toInt()
            centerX = centerXInput.text.toString().trim().toInt()
            centerZ = centerZInput.text.toString().trim().toInt()
            require(count in 1..100000) { "El número de seeds debe estar entre 1 y 100.000." }
            require(radius in 1..4096) { "El radio debe estar entre 1 y 4.096 bloques." }
            require(selectedStructures.isNotEmpty() || selectedBiomes.isNotEmpty()) {
                "Selecciona al menos un bioma o una estructura."
            }
        } catch (error: Exception) {
            status.text = error.message ?: "Parámetros inválidos."
            return
        }

        val version = versionSpinner.selectedItem.toString()
        val structureIds = selectedStructures.toIntArray()
        val biomeIds = selectedBiomes.toIntArray()
        searchButton.isEnabled = false
        status.text = "Buscando $count seeds · Bedrock $version…"
        resultsBox.removeAllViews()
        results.clear()
        worker.execute {
            try {
                val raw = nativeScan(
                    firstSeed, count, centerX, centerZ, radius, 64,
                    version, biomeIds, structureIds,
                )
                val grouped = LinkedHashMap<Long, MutableList<StructurePoint>>()
                val biomeBySeed = HashMap<Long, Int>()
                for (offset in raw.indices step 5) {
                    val seed = raw[offset]
                    val structureId = raw[offset + 2].toInt()
                    val points = grouped.getOrPut(seed) { mutableListOf() }
                    biomeBySeed[seed] = raw[offset + 1].toInt()
                    val structure = structures.firstOrNull { it.id == structureId }
                    if (structure != null) {
                        points += StructurePoint(
                            structureId, structure.name,
                            raw[offset + 3].toInt(), raw[offset + 4].toInt(),
                        )
                    }
                }
                val found = grouped.map { (seed, points) ->
                    SeedResult(seed, biomeBySeed[seed] ?: -1, points)
                }
                val context = SearchContext(version, centerX, centerZ, radius)
                runOnUiThread {
                    results += found
                    searchButton.isEnabled = true
                    status.text = "Búsqueda completa · ${found.size} resultados"
                    showResults(context)
                }
            } catch (error: Exception) {
                runOnUiThread {
                    searchButton.isEnabled = true
                    status.text = "Error: ${error.message ?: "no se pudo buscar"}"
                }
            }
        }
    }

    private fun showResults(context: SearchContext) {
        val shown = results.take(500)
        if (results.size > shown.size) {
            text("Mostrando los primeros 500 resultados de ${results.size}.", 12f, 0xff91a2b8.toInt())
        }
        shown.forEach { result ->
            val description = result.structures.joinToString { "${it.name} (${it.x}, ${it.z})" }
                .ifEmpty { "Coincidencia de bioma" }
            val row = button("Seed ${seedString(result.seed)} · $description")
            row.gravity = Gravity.START
            row.setOnClickListener { loadMap(result, context) }
            resultsBox.addView(row)
        }
        results.firstOrNull()?.let { loadMap(it, context) }
    }

    private fun loadMap(result: SeedResult, context: SearchContext) {
        status.text = "Generando mapa · seed ${seedString(result.seed)}…"
        worker.execute {
            try {
                val resolution = 96
                val biomes = nativeBiomeMap(
                    result.seed, context.version, context.centerX, context.centerZ,
                    context.radius, resolution,
                )
                runOnUiThread {
                    mapView.setData(
                        biomes, resolution, result.seed, result.structures,
                        context.centerX, context.centerZ, context.radius,
                    )
                    status.text =
                        "Seed ${seedString(result.seed)} · ${result.structures.size} estructuras candidatas"
                }
            } catch (error: Exception) {
                runOnUiThread { status.text = "Error al generar mapa: ${error.message}" }
            }
        }
    }

    private fun edit(value: String, label: String): EditText {
        fieldLabel(label)
        return EditText(this).apply {
            setText(value)
            setTextColor(Color.WHITE)
            setHintTextColor(0xff91a2b8.toInt())
            setSingleLine()
            setPadding(dp(10), dp(8), dp(10), dp(8))
            setBackgroundColor(0xff172235.toInt())
            root.addView(this)
        }
    }

    private fun parseSeed(text: String): Long {
        val value = text.trim()
        return try {
            if (value.startsWith("-")) value.toLong()
            else java.lang.Long.parseUnsignedLong(value)
        } catch (error: NumberFormatException) {
            throw IllegalArgumentException(
                "La seed debe ser un entero entre -2^63 y 2^64-1.",
                error,
            )
        }
    }

    private fun seedString(seed: Long): String = java.lang.Long.toUnsignedString(seed)

    private fun fieldLabel(value: String) {
        text(value, 12f, 0xff9fb0c4.toInt()).setPadding(0, dp(10), 0, dp(3))
    }

    private fun text(
        value: String,
        size: Float,
        color: Int,
        bold: Boolean = false,
    ): TextView = TextView(this).apply {
        text = value
        textSize = size
        setTextColor(color)
        if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
        root.addView(this)
    }

    private fun button(label: String): Button = Button(this).apply {
        text = label
        isAllCaps = false
        setTextColor(Color.WHITE)
        setBackgroundColor(0xff1b293d.toInt())
        setPadding(dp(8), dp(4), dp(8), dp(4))
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    override fun onDestroy() {
        worker.shutdownNow()
        super.onDestroy()
    }

}

private class SimpleSelectionListener(private val selected: () -> Unit) :
    android.widget.AdapterView.OnItemSelectedListener {
    override fun onItemSelected(
        parent: android.widget.AdapterView<*>?,
        view: View?,
        position: Int,
        id: Long,
    ) = selected()

    override fun onNothingSelected(parent: android.widget.AdapterView<*>?) = Unit
}

private class BiomeMapView(context: android.content.Context) : View(context) {
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val scaleDetector = ScaleGestureDetector(context, object : ScaleGestureDetector.SimpleOnScaleGestureListener() {
        override fun onScale(detector: ScaleGestureDetector): Boolean {
            zoom = (zoom * detector.scaleFactor).coerceIn(0.75f, 8f)
            invalidate()
            return true
        }
    })
    private var bitmap: Bitmap? = null
    private var seed = 0L
    private var markers: List<StructurePoint> = emptyList()
    private var centerX = 0
    private var centerZ = 0
    private var radius = 300
    private var zoom = 1f
    private var panX = 0f
    private var panY = 0f
    private var downX = 0f
    private var downY = 0f
    private var startPanX = 0f
    private var startPanY = 0f
    private val markerColors = listOf(
        0xfff1c65a.toInt(), 0xffff785f.toInt(), 0xff5dd6ff.toInt(),
        0xffd38aff.toInt(), 0xff63e6a5.toInt(), 0xffff9f43.toInt(),
        0xff78a6ff.toInt(), 0xffff6fae.toInt(), 0xffd6e36a.toInt(),
    )

    fun setData(
        biomeIds: IntArray,
        resolution: Int,
        mapSeed: Long,
        structurePoints: List<StructurePoint>,
        x: Int,
        z: Int,
        mapRadius: Int,
    ) {
        val pixels = IntArray(biomeIds.size) { biomeColor(biomeIds[it]) }
        bitmap = Bitmap.createBitmap(pixels, resolution, resolution, Bitmap.Config.ARGB_8888)
        seed = mapSeed
        markers = structurePoints
        centerX = x
        centerZ = z
        radius = mapRadius
        zoom = 1f
        panX = 0f
        panY = 0f
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        canvas.drawColor(0xff0b1220.toInt())
        val map = bitmap ?: run {
            paint.color = 0xff91a2b8.toInt()
            paint.textSize = 14f * resources.displayMetrics.scaledDensity
            canvas.drawText("Selecciona una seed para ver el mapa", 18f, height / 2f, paint)
            return
        }
        val size = min(width, height) * 0.88f * zoom
        val left = (width - size) / 2f + panX
        val top = (height - size) / 2f + panY
        paint.isFilterBitmap = false
        canvas.drawBitmap(map, null, android.graphics.RectF(left, top, left + size, top + size), paint)

        val stride = max(1, ((radius + 3) / 4 * 2 + map.width - 2) / (map.width - 1)) * 4
        val originX = Math.floorDiv(centerX, 4) - stride / 4 * (map.width - 1) / 2
        val originZ = Math.floorDiv(centerZ, 4) - stride / 4 * (map.height - 1) / 2
        val cell = stride.toFloat()
        fun point(x: Int, z: Int): Pair<Float, Float> {
            val px = left + (x - originX * 4f) / (cell * (map.width - 1)) * size
            val py = top + (z - originZ * 4f) / (cell * (map.height - 1)) * size
            return Pair(px, py)
        }
        val center = point(centerX, centerZ)
        drawMarker(canvas, center.first, center.second, 0xffffffff.toInt(), "•")
        markers.forEach { marker ->
            val location = point(marker.x, marker.z)
            drawMarker(
                canvas,
                location.first,
                location.second,
                markerColors[((marker.id % markerColors.size) + markerColors.size) % markerColors.size],
                structuresGlyph(marker.id),
            )
        }
        paint.color = Color.WHITE
        paint.textSize = 11f * resources.displayMetrics.scaledDensity
        canvas.drawText(
            "Bedrock map · seed ${java.lang.Long.toUnsignedString(seed)} · radio ${radius} bloques",
            10f,
            height - 12f,
            paint,
        )
    }

    private fun drawMarker(canvas: Canvas, x: Float, y: Float, color: Int, glyph: String) {
        val size = 8f * resources.displayMetrics.density
        paint.color = 0xff101827.toInt()
        canvas.drawCircle(x, y, size + 2, paint)
        paint.color = color
        canvas.drawCircle(x, y, size, paint)
        paint.color = 0xff102033.toInt()
        paint.textAlign = Paint.Align.CENTER
        paint.textSize = 9f * resources.displayMetrics.scaledDensity
        paint.typeface = android.graphics.Typeface.DEFAULT_BOLD
        canvas.drawText(glyph, x, y + paint.textSize * 0.35f, paint)
        paint.textAlign = Paint.Align.LEFT
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        scaleDetector.onTouchEvent(event)
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = event.x
                downY = event.y
                startPanX = panX
                startPanY = panY
                return true
            }
            MotionEvent.ACTION_MOVE -> if (!scaleDetector.isInProgress && event.pointerCount == 1) {
                panX = startPanX + event.x - downX
                panY = startPanY + event.y - downY
                invalidate()
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> return true
        }
        return true
    }

    private fun biomeColor(id: Int): Int = when (id) {
        0 -> 0xff20579c.toInt()
        1 -> 0xff72a94c.toInt()
        2 -> 0xffd6b96e.toInt()
        3 -> 0xff758b80.toInt()
        4 -> 0xff337e42.toInt()
        5 -> 0xff547b43.toInt()
        6 -> 0xff386d4d.toInt()
        7 -> 0xff3983b8.toInt()
        8 -> 0xff704841.toInt()
        9 -> 0xff795e8f.toInt()
        12 -> 0xffd1d9df.toInt()
        14 -> 0xffc27bad.toInt()
        16 -> 0xffdec897.toInt()
        21 -> 0xff24713d.toInt()
        23 -> 0xff438648.toInt()
        24 -> 0xff1c3f75.toInt()
        27 -> 0xff739c66.toInt()
        29 -> 0xff2a5737.toInt()
        35 -> 0xffa49d3f.toInt()
        37 -> 0xffb06032.toInt()
        44 -> 0xff40aea6.toInt()
        45 -> 0xff4aa0ad.toInt()
        46 -> 0xff4f7899.toInt()
        50 -> 0xffb5cfdc.toInt()
        170 -> 0xff69463d.toInt()
        171 -> 0xff972f3b.toInt()
        172 -> 0xff2d7268.toInt()
        173 -> 0xff494849.toInt()
        174 -> 0xff87755b.toInt()
        175 -> 0xff54834a.toInt()
        177 -> 0xff86b064.toInt()
        178 -> 0xff5b936a.toInt()
        179 -> 0xffbacfd8.toInt()
        180 -> 0xff818b89.toInt()
        181 -> 0xffd1e5eb.toInt()
        182 -> 0xff8f9083.toInt()
        183 -> 0xff403559.toInt()
        184 -> 0xff4b7d53.toInt()
        185 -> 0xff977ca0.toInt()
        186 -> 0xffa0aea1.toInt()
        else -> 0xff567a5b.toInt()
    }

    private fun structuresGlyph(id: Int): String = when (id) {
        1 -> "D"; 2 -> "J"; 3 -> "H"; 4 -> "I"; 5 -> "V"; 6 -> "R"
        7 -> "S"; 8 -> "M"; 9 -> "W"; 10 -> "P"; 11 -> "O"; 13 -> "A"
        18 -> "F"; 22 -> "N"; 23 -> "B"; 24 -> "E"; 27 -> "T"; 28 -> "C"
        else -> "?"
    }
}
