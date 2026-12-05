using System;
using System.Runtime.InteropServices;

internal static class SeedfinderNative
{
    private const string LibraryName = "seedfinder_unity";

    [StructLayout(LayoutKind.Sequential)]
    internal struct NativeMatch
    {
        public long seed;
        public int biomeId;
        public int structureId;
        public int structureX;
        public int structureZ;
    }

    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl,
        EntryPoint = "seedfinder_scan")]
    internal static extern int Scan(
        ulong firstSeed,
        uint seedCount,
        [MarshalAs(UnmanagedType.LPStr)] string minecraftVersion,
        int centerX,
        int centerZ,
        int radius,
        int biomeScale,
        [In] int[] biomeIds,
        int biomeCount,
        [In] int[] structureIds,
        int structureCount,
        [Out] NativeMatch[] output,
        uint outputCapacity,
        out uint checkedCount);

    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl,
        EntryPoint = "seedfinder_generate_biome_map")]
    internal static extern int GenerateBiomeMap(
        ulong seed,
        [MarshalAs(UnmanagedType.LPStr)] string minecraftVersion,
        int centerX,
        int centerZ,
        int radius,
        int resolution,
        [Out] int[] biomeIds);
}
