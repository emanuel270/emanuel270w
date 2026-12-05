using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

public sealed class BedrockSeed2DApp : MonoBehaviour
{
    private const int BatchSize = 512;
    private const int MaxSeeds = 100000;
    private const int MaxVisibleResults = 5000;
    private const int MapResolution = 96;

    private static readonly string[] Versions =
    {
        "1.18.0", "1.19.0", "1.20.0", "1.21.0", "1.21.50", "1.21.60"
    };

    private static readonly StructureDefinition[] Structures =
    {
        new(1, "Templo del desierto", "PY", 0),
        new(2, "Templo de la jungla", "JT", 1),
        new(3, "Cabaña del pantano", "SH", 0),
        new(4, "Iglú", "IG", 0),
        new(5, "Aldea", "V", 0),
        new(6, "Ruinas oceánicas", "OR", 0),
        new(7, "Naufragio", "S", 0),
        new(8, "Monumento oceánico", "OM", 0),
        new(9, "Mansión del bosque", "M", 0),
        new(10, "Puesto de saqueadores", "PO", 0),
        new(11, "Portal en ruinas", "RP", 0),
        new(13, "Ciudad antigua", "AC", 1),
        new(18, "Fortaleza", "F", 0),
        new(22, "Fortaleza del Nether", "NF", 0),
        new(23, "Bastión", "B", 0),
        new(24, "Ciudad del End", "EC", 0),
        new(27, "Ruinas del sendero", "TR", 2),
        new(28, "Cámaras de prueba", "TC", 3)
    };

    private static readonly BiomeDefinition[] Biomes =
    {
        new(0, "Océano", 0), new(1, "Llanuras", 0), new(2, "Desierto", 0),
        new(3, "Colinas ventosas", 0), new(4, "Bosque", 0), new(5, "Taiga", 0),
        new(6, "Pantano", 0), new(7, "Río", 0), new(8, "Nether", 0),
        new(9, "El End", 0), new(12, "Llanuras nevadas", 0),
        new(14, "Campos de setas", 0), new(16, "Playa", 0),
        new(21, "Jungla", 0), new(23, "Jungla dispersa", 0),
        new(24, "Océano profundo", 0), new(27, "Bosque de abedules", 0),
        new(29, "Bosque oscuro", 0), new(35, "Sabana", 0),
        new(37, "Badlands", 0), new(44, "Océano cálido", 0),
        new(45, "Océano templado", 0), new(46, "Océano frío", 0),
        new(50, "Océano helado profundo", 0),
        new(170, "Valle de almas", 0), new(171, "Bosque carmesí", 0),
        new(172, "Bosque distorsionado", 0), new(173, "Deltas de basalto", 0),
        new(174, "Cuevas de estalactitas", 0), new(175, "Cuevas frondosas", 0),
        new(177, "Pradera", 0), new(178, "Arboleda", 0),
        new(179, "Laderas nevadas", 0), new(180, "Picos escarpados", 0),
        new(181, "Picos helados", 0), new(182, "Picos pedregosos", 0),
        new(183, "Oscuridad profunda", 1), new(184, "Pantano de manglares", 1),
        new(185, "Arboleda de cerezos", 2), new(186, "Jardín pálido", 4)
    };

    private static readonly Color32[] StructureColors =
    {
        new(241, 198, 90, 255), new(255, 120, 95, 255),
        new(93, 214, 255, 255), new(211, 138, 255, 255),
        new(99, 230, 165, 255), new(255, 159, 67, 255),
        new(120, 166, 255, 255), new(255, 111, 174, 255),
        new(214, 227, 106, 255), new(185, 165, 139, 255),
        new(67, 217, 194, 255), new(233, 161, 255, 255)
    };

    private readonly List<Toggle> _structureToggles = new();
    private readonly List<Toggle> _biomeToggles = new();
    private readonly List<GameObject> _mapMarkers = new();
    private InputField _seedInput;
    private InputField _countInput;
    private InputField _radiusInput;
    private Text _versionLabel;
    private Text _status;
    private Text _resultsText;
    private Text _searchButtonText;
    private Button _previousResultButton;
    private Button _nextResultButton;
    private RawImage _mapImage;
    private Texture2D _mapTexture;
    private List<SeedResult> _searchResults = new();
    private int _selectedResult;
    private int _mapRadius;
    private string _mapVersion;
    private bool _mapLoading;
    private int _versionIndex = Versions.Length - 1;
    private int _progress;
    private CancellationTokenSource _cancellation;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    private static void StartApplication()
    {
        if (FindObjectOfType<BedrockSeed2DApp>() != null)
            return;
        new GameObject("BedrockSeed2D").AddComponent<BedrockSeed2DApp>();
    }
    private void Start()
    {
        BuildInterface();
    }

    private void OnDestroy()
    {
        _cancellation?.Cancel();
        _cancellation?.Dispose();
        if (_mapTexture != null)
            Destroy(_mapTexture);
    }

    private void BuildInterface()
    {
        var eventSystem = FindObjectOfType<EventSystem>();
        if (eventSystem == null)
        {
            var input = new GameObject("EventSystem");
            eventSystem = input.AddComponent<EventSystem>();
            input.AddComponent<StandaloneInputModule>();
        }

        var canvasObject = new GameObject("Canvas", typeof(Canvas),
            typeof(CanvasScaler), typeof(GraphicRaycaster));
        var canvas = canvasObject.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = canvasObject.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(900, 1600);
        scaler.matchWidthOrHeight = 0.5f;

        var scrollObject = new GameObject("ScrollView", typeof(RectTransform),
            typeof(Image), typeof(ScrollRect));
        scrollObject.transform.SetParent(canvas.transform, false);
        Stretch(scrollObject.GetComponent<RectTransform>());
        scrollObject.GetComponent<Image>().color = new Color32(13, 20, 33, 255);
        var scroll = scrollObject.GetComponent<ScrollRect>();
        scroll.horizontal = false;

        var viewport = CreateRect("Viewport", scrollObject.transform);
        Stretch(viewport);
        var viewportImage = viewport.gameObject.AddComponent<Image>();
        viewportImage.color = Color.white;
        viewport.gameObject.AddComponent<Mask>().showMaskGraphic = false;

        var content = CreateRect("Content", viewport);
        content.anchorMin = new Vector2(0, 1);
        content.anchorMax = new Vector2(1, 1);
        content.pivot = new Vector2(0.5f, 1);
        content.anchoredPosition = Vector2.zero;
        content.sizeDelta = Vector2.zero;
        var layout = content.gameObject.AddComponent<VerticalLayoutGroup>();
        layout.padding = new RectOffset(24, 24, 18, 30);
        layout.spacing = 12;
        layout.childControlWidth = true;
        layout.childControlHeight = true;
        layout.childForceExpandWidth = true;
        layout.childForceExpandHeight = false;
        content.gameObject.AddComponent<ContentSizeFitter>().verticalFit =
            ContentSizeFitter.FitMode.PreferredSize;
        scroll.viewport = viewport;
        scroll.content = content;

        AddText(content, "BedrockSeed2D", 40, Color.white, 60, FontStyle.Bold);
        AddText(content, "Buscador local de seeds Bedrock · Unity para Android",
            20, new Color32(145, 162, 184, 255), 34);
        _seedInput = AddInput(content, "Seed inicial", "0");
        _countInput = AddInput(content, "Seeds a probar (máx. 100 000)", "10000");
        _radiusInput = AddInput(content, "Radio de búsqueda (bloques)", "300");
        _versionLabel = AddButton(content, "", CycleVersion, 58, 24);
        UpdateVersionLabel();

        AddText(content, "BIOMAS · basta con que aparezca uno dentro del radio",
            19, new Color32(159, 176, 196, 255), 50, FontStyle.Bold);
        foreach (var biome in Biomes)
            _biomeToggles.Add(CreateToggleRow(
                content, biome.Name, "B", BiomeColor(biome.Id), false));

        AddText(content, "ESTRUCTURAS · se exigen todas las seleccionadas",
            19, new Color32(159, 176, 196, 255), 34, FontStyle.Bold);
        foreach (var structure in Structures)
            _structureToggles.Add(CreateToggleRow(
                content, structure.Name, structure.Glyph,
                StructureColor(structure.Id), structure.Id == 5));

        var buttons = CreatePanel(content, 64, Color.clear);
        var buttonsLayout = buttons.AddComponent<HorizontalLayoutGroup>();
        buttonsLayout.spacing = 10;
        buttonsLayout.childControlWidth = true;
        buttonsLayout.childControlHeight = true;
        buttonsLayout.childForceExpandWidth = true;
        buttonsLayout.childForceExpandHeight = true;
        var search = AddButton(buttons.transform, "Buscar", StartSearch, 58, 22);
        search.GetComponent<LayoutElement>().flexibleWidth = 1;
        _searchButtonText = search;
        var cancel = AddButton(buttons.transform, "Detener", CancelSearch, 58, 20);
        cancel.GetComponent<LayoutElement>().flexibleWidth = 1;

        _status = AddText(content, "Listo", 18,
            new Color32(145, 162, 184, 255), 48);
        var mapPanel = CreatePanel(content, 620, new Color32(18, 28, 43, 255));
        mapPanel.name = "BiomeMap";
        var imageObject = new GameObject("MapImage", typeof(RectTransform),
            typeof(RawImage), typeof(AspectRatioFitter));
        imageObject.transform.SetParent(mapPanel.transform, false);
        _mapImage = imageObject.GetComponent<RawImage>();
        _mapImage.color = Color.white;
        _mapImage.raycastTarget = false;
        _mapImage.rectTransform.anchorMin = new Vector2(0.04f, 0.04f);
        _mapImage.rectTransform.anchorMax = new Vector2(0.96f, 0.96f);
        _mapImage.rectTransform.offsetMin = Vector2.zero;
        _mapImage.rectTransform.offsetMax = Vector2.zero;
        var aspect = imageObject.GetComponent<AspectRatioFitter>();
        aspect.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
        aspect.aspectRatio = 1;
        var navigation = CreatePanel(content, 58, Color.clear);
        var navigationLayout = navigation.AddComponent<HorizontalLayoutGroup>();
        navigationLayout.spacing = 10;
        navigationLayout.childControlWidth = true;
        navigationLayout.childControlHeight = true;
        navigationLayout.childForceExpandWidth = true;
        navigationLayout.childForceExpandHeight = true;
        var previous = AddButton(navigation.transform, "Seed anterior",
            ShowPreviousResult, 54, 18);
        _previousResultButton = previous.GetComponentInParent<Button>();
        var next = AddButton(navigation.transform, "Siguiente seed",
            ShowNextResult, 54, 18);
        _nextResultButton = next.GetComponentInParent<Button>();
        UpdateResultNavigation();
        _resultsText = AddText(content,
            "El mapa muestra biomas y todos los candidatos de estructura para la seed seleccionada.",
            18, new Color32(196, 211, 225, 255), 100);
        _resultsText.verticalOverflow = VerticalWrapMode.Overflow;

        AddText(content,
            "Estimaciones de cubiomes-bedrock. Comprueba las ubicaciones dentro del juego.",
            16, new Color32(145, 162, 184, 255), 56);
    }

    private void CycleVersion()
    {
        _versionIndex = (_versionIndex + 1) % Versions.Length;
        UpdateVersionLabel();
        UpdateStructureVisibility();
    }

    private void UpdateVersionLabel()
    {
        _versionLabel.text = $"Versión Bedrock: {Versions[_versionIndex]}  ·  Cambiar";
    }

    private void UpdateStructureVisibility()
    {
        for (var index = 0; index < Biomes.Length; index++)
        {
            var available = _versionIndex >= Biomes[index].MinimumVersionIndex;
            _biomeToggles[index].interactable = available;
            _biomeToggles[index].transform.parent
                .GetComponent<CanvasGroup>().alpha = available ? 1f : 0.4f;
            if (!available)
                _biomeToggles[index].isOn = false;
        }

        for (var index = 0; index < Structures.Length; index++)
        {
            var minimumVersion = Structures[index].MinimumVersionIndex;
            var available = _versionIndex >= minimumVersion;
            _structureToggles[index].interactable = available;
            var row = _structureToggles[index].transform.parent.gameObject;
            row.GetComponent<CanvasGroup>().alpha = available ? 1f : 0.4f;
            if (!available)
                _structureToggles[index].isOn = false;
        }
    }

    private async void StartSearch()
    {
        if (_cancellation != null)
            return;
        if (!ulong.TryParse(_seedInput.text, NumberStyles.Integer,
                CultureInfo.InvariantCulture, out var firstSeed) ||
            !int.TryParse(_countInput.text, out var count) ||
            count < 1 || count > MaxSeeds ||
            !int.TryParse(_radiusInput.text, out var radius) ||
            radius < 1 || radius > 4096)
        {
            _status.text = "Seed, cantidad o radio no válidos.";
            return;
        }

        var selectedStructures = Structures
            .Where((structure, index) => _structureToggles[index].isOn)
            .Select(structure => structure.Id)
            .ToArray();
        var selectedBiomes = Biomes
            .Where((biome, index) => _biomeToggles[index].isOn)
            .Select(biome => biome.Id)
            .ToArray();
        if (selectedStructures.Length == 0 && selectedBiomes.Length == 0)
        {
            _status.text = "Selecciona al menos un bioma o una estructura.";
            return;
        }

        _cancellation = new CancellationTokenSource();
        _progress = 0;
        _searchButtonText.text = "Buscando…";
        _status.text = $"Analizando 0 / {count:N0} seeds";
        var version = Versions[_versionIndex];
        List<SeedResult> results;
        try
        {
            var token = _cancellation.Token;
            var task = Task.Run(() => Search(firstSeed, count, radius, version,
                selectedBiomes, selectedStructures, token));
            while (!task.IsCompleted)
            {
                _status.text = $"Analizando {Math.Min(_progress, count):N0} / {count:N0} seeds";
                await Task.Delay(150);
            }
            results = await task;
            _searchResults = results;
            _selectedResult = 0;
            _mapRadius = radius;
            _mapVersion = version;
            UpdateResultNavigation();
            _status.text = _cancellation.IsCancellationRequested
                ? $"Detenido · {results.Count:N0} coincidencias"
                : $"Terminado · {results.Count:N0} coincidencias";
        }
        catch (Exception exception)
        {
            _status.text = $"Falló la búsqueda: {exception.Message}";
            _resultsText.text = exception.ToString();
            return;
        }
        finally
        {
            _cancellation?.Dispose();
            _cancellation = null;
            _searchButtonText.text = "Buscar";
        }

        if (results.Count > 0)
            await ShowResult(results[0], radius, version);
        else
            _resultsText.text = "No se encontraron seeds con todas las estructuras seleccionadas.";
    }

    private void CancelSearch()
    {
        _cancellation?.Cancel();
    }

    private async void ShowPreviousResult()
    {
        if (_mapLoading || _selectedResult == 0)
            return;
        _selectedResult--;
        UpdateResultNavigation();
        await ShowResult(_searchResults[_selectedResult], _mapRadius, _mapVersion);
    }

    private async void ShowNextResult()
    {
        if (_mapLoading || _selectedResult + 1 >= _searchResults.Count)
            return;
        _selectedResult++;
        UpdateResultNavigation();
        await ShowResult(_searchResults[_selectedResult], _mapRadius, _mapVersion);
    }

    private void UpdateResultNavigation()
    {
        if (_previousResultButton == null || _nextResultButton == null)
            return;
        _previousResultButton.interactable = !_mapLoading && _selectedResult > 0;
        _nextResultButton.interactable =
            !_mapLoading && _selectedResult + 1 < _searchResults.Count;
    }

    private List<SeedResult> Search(
        ulong firstSeed,
        int count,
        int radius,
        string version,
        int[] biomeIds,
        int[] structureIds,
        CancellationToken cancellationToken)
    {
        var grouped = new Dictionary<ulong, SeedResult>();
        var processed = 0;
        while (processed < count && !cancellationToken.IsCancellationRequested)
        {
            var batchCount = Math.Min(BatchSize, count - processed);
            var capacity = batchCount * Math.Max(1, structureIds.Length);
            var output = new SeedfinderNative.NativeMatch[capacity];
            var code = SeedfinderNative.Scan(
                unchecked(firstSeed + (ulong)processed),
                (uint)batchCount,
                version,
                0,
                0,
                radius,
                64,
                biomeIds,
                biomeIds.Length,
                structureIds,
                structureIds.Length,
                output,
                (uint)capacity,
                out var checkedCount);
            if (code < 0 || checkedCount != batchCount)
                throw new InvalidOperationException($"El motor nativo devolvió {code}.");

            for (var index = 0; index < code; index++)
            {
                var match = output[index];
                var seed = unchecked((ulong)match.seed);
                if (!grouped.TryGetValue(seed, out var result))
                {
                    if (grouped.Count >= MaxVisibleResults)
                        continue;
                    result = new SeedResult(seed, match.biomeId);
                    grouped.Add(seed, result);
                }
                if (match.structureId >= 0)
                    result.Structures.Add(new StructureResult(
                        match.structureId, match.structureX, match.structureZ));
            }
            processed += (int)checkedCount;
            Interlocked.Exchange(ref _progress, processed);
        }
        return grouped.Values.ToList();
    }

    private async Task ShowResult(SeedResult result, int radius, string version)
    {
        _mapLoading = true;
        UpdateResultNavigation();
        try
        {
            _resultsText.text =
                $"Resultado {_selectedResult + 1}/{_searchResults.Count} · " +
                $"Seed {result.Seed} · {BiomeName(result.BiomeId)}\n" +
                string.Join("\n", result.Structures.Select(item =>
                    $"{StructureName(item.Id)} · X {item.X}, Z {item.Z}"));
            ClearMap();
            var biomeIds = new int[MapResolution * MapResolution];
            var code = await Task.Run(() => SeedfinderNative.GenerateBiomeMap(
                result.Seed, version, 0, 0, radius, MapResolution, biomeIds));
            if (code != 0)
            {
                _status.text = $"No se pudo generar el mapa ({code}).";
                return;
            }

            var radiusCells = (radius + 3) / 4;
            var stride = Math.Max(
                1, (radiusCells * 2 + MapResolution - 2) / (MapResolution - 1));
            var origin = -((stride * (MapResolution - 1) + 1) / 2) * 4;
            var pixels = new Color32[biomeIds.Length];
            for (var row = 0; row < MapResolution; row++)
            for (var column = 0; column < MapResolution; column++)
            {
                var source = row * MapResolution + column;
                var destination = (MapResolution - 1 - row) * MapResolution + column;
                pixels[destination] = BiomeColor(biomeIds[source]);
            }

            if (_mapTexture != null)
                Destroy(_mapTexture);
            _mapTexture = new Texture2D(
                MapResolution, MapResolution, TextureFormat.RGBA32, false)
            {
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp
            };
            _mapTexture.SetPixels32(pixels);
            _mapTexture.Apply(false, false);
            _mapImage.texture = _mapTexture;
            AddMapMarkers(result.Structures, stride, origin);
        }
        catch (Exception exception)
        {
            _status.text = $"No se pudo mostrar el mapa: {exception.Message}";
            _resultsText.text = exception.ToString();
        }
        finally
        {
            _mapLoading = false;
            UpdateResultNavigation();
        }
    }

    private void AddMapMarkers(
        IReadOnlyList<StructureResult> structures, int stride, int origin)
    {
        foreach (var marker in _mapMarkers)
            Destroy(marker);
        _mapMarkers.Clear();
        foreach (var structure in structures)
        {
            var marker = new GameObject($"Structure_{structure.Id}", typeof(RectTransform),
                typeof(Image));
            marker.transform.SetParent(_mapImage.transform, false);
            var rect = marker.GetComponent<RectTransform>();
            var denominator = stride * (MapResolution - 1) * 4f;
            var u = Mathf.Clamp01((structure.X - origin) / denominator);
            var v = Mathf.Clamp01(1f - (structure.Z - origin) / denominator);
            rect.anchorMin = new Vector2(u, v);
            rect.anchorMax = new Vector2(u, v);
            rect.anchoredPosition = Vector2.zero;
            rect.sizeDelta = new Vector2(42, 42);
            var image = marker.GetComponent<Image>();
            image.color = StructureColor(structure.Id);
            var glyph = AddText(marker.transform, StructureGlyph(structure.Id), 13,
                new Color32(16, 32, 51, 255), 42, FontStyle.Bold);
            Stretch(glyph.rectTransform);
            glyph.alignment = TextAnchor.MiddleCenter;
            _mapMarkers.Add(marker);
        }
    }

    private void ClearMap()
    {
        if (_mapTexture != null)
            Destroy(_mapTexture);
        _mapTexture = null;
        _mapImage.texture = null;
        foreach (var marker in _mapMarkers)
            Destroy(marker);
        _mapMarkers.Clear();
    }

    private static Color32 BiomeColor(int id)
    {
        switch (id)
        {
            case 0: return new Color32(32, 87, 156, 255);
            case 1: return new Color32(114, 169, 76, 255);
            case 2: return new Color32(214, 185, 110, 255);
            case 3: return new Color32(117, 139, 128, 255);
            case 4: return new Color32(51, 126, 66, 255);
            case 5: return new Color32(84, 123, 67, 255);
            case 6: return new Color32(56, 109, 77, 255);
            case 7: return new Color32(57, 131, 184, 255);
            case 8: return new Color32(112, 72, 65, 255);
            case 9: return new Color32(121, 94, 143, 255);
            case 12: return new Color32(209, 217, 223, 255);
            case 14: return new Color32(194, 123, 173, 255);
            case 16: return new Color32(222, 200, 151, 255);
            case 21: return new Color32(36, 113, 61, 255);
            case 23: return new Color32(67, 134, 72, 255);
            case 24: return new Color32(28, 63, 117, 255);
            case 27: return new Color32(115, 156, 102, 255);
            case 29: return new Color32(42, 87, 55, 255);
            case 35: return new Color32(164, 157, 63, 255);
            case 37: return new Color32(176, 96, 50, 255);
            case 44: return new Color32(64, 174, 166, 255);
            case 45: return new Color32(74, 160, 173, 255);
            case 46: return new Color32(79, 120, 153, 255);
            case 50: return new Color32(181, 207, 220, 255);
            case 170: return new Color32(105, 70, 61, 255);
            case 171: return new Color32(143, 54, 60, 255);
            case 172: return new Color32(45, 114, 104, 255);
            case 173: return new Color32(73, 72, 73, 255);
            case 174: return new Color32(135, 117, 91, 255);
            case 175: return new Color32(84, 131, 74, 255);
            case 177: return new Color32(134, 176, 100, 255);
            case 178: return new Color32(91, 147, 106, 255);
            case 179: return new Color32(186, 207, 216, 255);
            case 180: return new Color32(129, 139, 137, 255);
            case 181: return new Color32(209, 229, 235, 255);
            case 182: return new Color32(143, 144, 131, 255);
            case 183: return new Color32(64, 53, 89, 255);
            case 184: return new Color32(75, 125, 83, 255);
            case 185: return new Color32(151, 124, 160, 255);
            case 186: return new Color32(160, 174, 161, 255);
            default: return new Color32(86, 122, 91, 255);
        }
    }

    private static Color32 StructureColor(int id) =>
        StructureColors[Math.Abs(id) % StructureColors.Length];

    private static string BiomeName(int id)
    {
        if (id < 0)
            return "Sin filtro";
        return Biomes.FirstOrDefault(item => item.Id == id)?.Name ?? $"Bioma {id}";
    }

    private static string StructureGlyph(int id) =>
        Structures.FirstOrDefault(item => item.Id == id)?.Glyph ?? "?";

    private static string StructureName(int id) =>
        Structures.FirstOrDefault(item => item.Id == id)?.Name ?? $"Estructura {id}";

    private static RectTransform CreateRect(string name, Transform parent)
    {
        var item = new GameObject(name, typeof(RectTransform));
        item.transform.SetParent(parent, false);
        return item.GetComponent<RectTransform>();
    }

    private static GameObject CreatePanel(Transform parent, float height, Color color)
    {
        var panel = new GameObject("Panel", typeof(RectTransform), typeof(Image),
            typeof(LayoutElement));
        panel.transform.SetParent(parent, false);
        panel.GetComponent<Image>().color = color;
        panel.GetComponent<LayoutElement>().preferredHeight = height;
        return panel;
    }

    private static Toggle CreateToggleRow(
        Transform parent, string label, string glyph, Color color, bool selected)
    {
        var row = CreatePanel(parent, 54, new Color32(18, 28, 43, 255));
        row.name = label;
        var horizontal = row.AddComponent<HorizontalLayoutGroup>();
        horizontal.padding = new RectOffset(12, 12, 4, 4);
        horizontal.spacing = 10;
        horizontal.childAlignment = TextAnchor.MiddleLeft;
        horizontal.childControlHeight = true;
        horizontal.childControlWidth = true;
        horizontal.childForceExpandWidth = false;

        var icon = AddText(row.transform, glyph, 18, color, 42, FontStyle.Bold);
        icon.alignment = TextAnchor.MiddleCenter;
        icon.GetComponent<LayoutElement>().preferredWidth = 48;
        var text = AddText(row.transform, label, 19, Color.white, 42);
        text.GetComponent<LayoutElement>().flexibleWidth = 1;
        var toggleObject = new GameObject("Selected", typeof(RectTransform),
            typeof(Toggle), typeof(Image), typeof(LayoutElement));
        toggleObject.transform.SetParent(row.transform, false);
        var toggleImage = toggleObject.GetComponent<Image>();
        toggleImage.color = new Color32(13, 22, 36, 255);
        toggleObject.GetComponent<LayoutElement>().preferredWidth = 42;
        var toggle = toggleObject.GetComponent<Toggle>();
        toggle.isOn = selected;
        toggle.targetGraphic = toggleImage;
        var indicatorObject = new GameObject("Checkmark", typeof(RectTransform), typeof(Image));
        indicatorObject.transform.SetParent(toggleObject.transform, false);
        var indicatorRect = indicatorObject.GetComponent<RectTransform>();
        indicatorRect.anchorMin = new Vector2(0.25f, 0.25f);
        indicatorRect.anchorMax = new Vector2(0.75f, 0.75f);
        indicatorRect.offsetMin = Vector2.zero;
        indicatorRect.offsetMax = Vector2.zero;
        var indicator = indicatorObject.GetComponent<Image>();
        indicator.color = new Color32(81, 214, 165, 255);
        toggle.graphic = indicator;
        row.AddComponent<CanvasGroup>();
        return toggle;
    }

    private static Text AddText(
        Transform parent, string value, int size, Color color, float height,
        FontStyle style = FontStyle.Normal)
    {
        var textObject = new GameObject("Text", typeof(RectTransform), typeof(Text),
            typeof(LayoutElement));
        textObject.transform.SetParent(parent, false);
        var text = textObject.GetComponent<Text>();
        text.text = value;
        text.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
        text.fontSize = size;
        text.fontStyle = style;
        text.color = color;
        text.alignment = TextAnchor.MiddleLeft;
        text.horizontalOverflow = HorizontalWrapMode.Wrap;
        text.verticalOverflow = VerticalWrapMode.Truncate;
        textObject.GetComponent<LayoutElement>().preferredHeight = height;
        return text;
    }

    private static InputField AddInput(Transform parent, string label, string initialValue)
    {
        AddText(parent, label, 18, new Color32(159, 176, 196, 255), 32);
        var inputObject = new GameObject("Input", typeof(RectTransform), typeof(Image),
            typeof(InputField), typeof(LayoutElement));
        inputObject.transform.SetParent(parent, false);
        inputObject.GetComponent<Image>().color = new Color32(13, 22, 36, 255);
        inputObject.GetComponent<LayoutElement>().preferredHeight = 58;
        var input = inputObject.GetComponent<InputField>();
        input.targetGraphic = inputObject.GetComponent<Image>();
        input.textComponent = AddText(inputObject.transform, initialValue, 22,
            Color.white, 52);
        Stretch(input.textComponent.rectTransform);
        input.textComponent.rectTransform.offsetMin = new Vector2(12, 0);
        input.textComponent.rectTransform.offsetMax = new Vector2(-12, 0);
        input.text = initialValue;
        input.contentType = InputField.ContentType.Standard;
        input.lineType = InputField.LineType.SingleLine;
        return input;
    }

    private static Text AddButton(
        Transform parent, string label, Action callback, float height, int fontSize)
    {
        var buttonObject = new GameObject("Button", typeof(RectTransform),
            typeof(Image), typeof(Button), typeof(LayoutElement));
        buttonObject.transform.SetParent(parent, false);
        buttonObject.GetComponent<Image>().color = new Color32(34, 57, 75, 255);
        buttonObject.GetComponent<LayoutElement>().preferredHeight = height;
        buttonObject.GetComponent<Button>().onClick.AddListener(() => callback());
        var text = AddText(buttonObject.transform, label, fontSize, Color.white,
            height, FontStyle.Bold);
        Stretch(text.rectTransform);
        text.alignment = TextAnchor.MiddleCenter;
        return text;
    }

    private static void Stretch(RectTransform rect)
    {
        rect.anchorMin = Vector2.zero;
        rect.anchorMax = Vector2.one;
        rect.offsetMin = Vector2.zero;
        rect.offsetMax = Vector2.zero;
    }

    private sealed class StructureDefinition
    {
        public readonly int Id;
        public readonly string Name;
        public readonly string Glyph;
        public readonly int MinimumVersionIndex;

        public StructureDefinition(int id, string name, string glyph, int minimumVersionIndex)
        {
            Id = id;
            Name = name;
            Glyph = glyph;
            MinimumVersionIndex = minimumVersionIndex;
        }
    }

    private sealed class BiomeDefinition
    {
        public readonly int Id;
        public readonly string Name;
        public readonly int MinimumVersionIndex;

        public BiomeDefinition(int id, string name, int minimumVersionIndex)
        {
            Id = id;
            Name = name;
            MinimumVersionIndex = minimumVersionIndex;
        }
    }

    private sealed class StructureResult
    {
        public readonly int Id;
        public readonly int X;
        public readonly int Z;

        public StructureResult(int id, int x, int z)
        {
            Id = id;
            X = x;
            Z = z;
        }
    }

    private sealed class SeedResult
    {
        public readonly ulong Seed;
        public readonly int BiomeId;
        public readonly List<StructureResult> Structures = new();

        public SeedResult(ulong seed, int biomeId)
        {
            Seed = seed;
            BiomeId = biomeId;
        }
    }
}
