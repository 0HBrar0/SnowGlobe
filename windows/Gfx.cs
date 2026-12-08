using System.Numerics;
using System.Runtime.InteropServices;
using Vortice.Direct2D1;
using Vortice.Direct3D;
using Vortice.Direct3D11;
using Vortice.DirectComposition;
using Vortice.DirectWrite;
using Vortice.DXGI;
using Vortice.Mathematics;
using Vortice.WIC;
using D2DAlpha = Vortice.DCommon.AlphaMode;
using PixelFormat = Vortice.DCommon.PixelFormat;

namespace SnowGlobe;

/// <summary>Shared GPU objects. One D3D/D2D device for every window.</summary>
public static class Gfx
{
    public static ID3D11Device D3D;
    public static IDXGIDevice1 Dxgi;
    public static IDXGIFactory2 DxgiFactory;
    public static ID2D1Factory1 D2DFactory;
    public static ID2D1Device D2D;
    public static IDCompositionDevice DComp;
    public static IDWriteFactory DW;
    public static IWICImagingFactory Wic;
    public static ID2D1DeviceContext Loader;      // used only to create shared bitmaps
    public static IDWriteFontCollection Fonts;
    public static string AssetDir;
    static readonly Dictionary<string, ID2D1Bitmap1> bitmaps = new();
    public static readonly object Lock = new();

    public static void Init()
    {
        AssetDir = Path.Combine(AppContext.BaseDirectory, "assets");
        D3D11.D3D11CreateDevice(null, DriverType.Hardware, DeviceCreationFlags.BgraSupport,
            new[] { Vortice.Direct3D.FeatureLevel.Level_11_1, Vortice.Direct3D.FeatureLevel.Level_11_0, Vortice.Direct3D.FeatureLevel.Level_10_1 }, out D3D).CheckError();
        Dxgi = D3D.QueryInterface<IDXGIDevice1>();
        Dxgi.MaximumFrameLatency = 1;
        DxgiFactory = Dxgi.GetAdapter().GetParent<IDXGIFactory2>();
        D2DFactory = D2D1.D2D1CreateFactory<ID2D1Factory1>(Vortice.Direct2D1.FactoryType.MultiThreaded);
        D2D = D2DFactory.CreateDevice(Dxgi);
        DComp = Vortice.DirectComposition.DComp.DCompositionCreateDevice<IDCompositionDevice>(Dxgi);
        DW = DWrite.DWriteCreateFactory<IDWriteFactory>(Vortice.DirectWrite.FactoryType.Shared);
        Wic = new IWICImagingFactory();
        Loader = D2D.CreateDeviceContext(DeviceContextOptions.None);
        LoadFonts();
    }

    static void LoadFonts()
    {
        try
        {
            var f5 = DW.QueryInterface<IDWriteFactory5>();
            IDWriteFontSetBuilder1 b = f5.CreateFontSetBuilder();
            foreach (var name in new[] { "Fredoka.ttf", "Nunito.ttf" })
            {
                string p = Path.Combine(AssetDir, "fonts", name);
                if (File.Exists(p)) b.AddFontFile(DW.CreateFontFileReference(p));
            }
            Fonts = f5.CreateFontCollectionFromFontSet(b.CreateFontSet());
        }
        catch (Exception e) { Log.Write("fonts: " + e.Message); Fonts = null; }
    }

    public static IDWriteTextFormat Text(string family, float size, int weight = 500)
    {
        IDWriteTextFormat f;
        try
        {
            f = DW.CreateTextFormat(family, Fonts, (FontWeight)weight, Vortice.DirectWrite.FontStyle.Normal, FontStretch.Normal, size, "en-us");
        }
        catch
        {
            f = DW.CreateTextFormat("Segoe UI", (FontWeight)weight, Vortice.DirectWrite.FontStyle.Normal, size);
        }
        f.WordWrapping = WordWrapping.Wrap;
        return f;
    }

    public static readonly BitmapProperties1 PremulProps =
        new(new PixelFormat(Format.B8G8R8A8_UNorm, D2DAlpha.Premultiplied), 96, 96, BitmapOptions.None);

    /// <summary>Loads assets/&lt;rel&gt; once; null when the file is missing.</summary>
    public static ID2D1Bitmap1 Bitmap(string rel)
    {
        lock (bitmaps)
        {
            if (bitmaps.TryGetValue(rel, out var b)) return b;
            string path = Path.Combine(AssetDir, rel.Replace('/', Path.DirectorySeparatorChar));
            ID2D1Bitmap1 bmp = null;
            if (File.Exists(path))
            {
                try
                {
                    using var dec = Wic.CreateDecoderFromFileName(path, FileAccess.Read, DecodeOptions.CacheOnLoad);
                    using var frame = dec.GetFrame(0);
                    using var conv = Wic.CreateFormatConverter();
                    conv.Initialize(frame, Vortice.WIC.PixelFormat.Format32bppPBGRA);
                    lock (Lock) bmp = Loader.CreateBitmapFromWicBitmap(conv, PremulProps);
                }
                catch (Exception e) { Log.Write("bitmap " + rel + ": " + e.Message); }
            }
            else Log.Write("missing asset " + rel);
            bitmaps[rel] = bmp;
            return bmp;
        }
    }

    public static unsafe ID2D1Bitmap1 BitmapFromPixels(int w, int h, uint[] bgraPremul)
    {
        fixed (uint* p = bgraPremul)
            lock (Lock) return Loader.CreateBitmap(new SizeI(w, h), (IntPtr)p, (uint)(w * 4), PremulProps);
    }
}

/// <summary>A window's swap chain, bound to it through DirectComposition.</summary>
public sealed class Layer : IDisposable
{
    public IntPtr Hwnd;
    public IDXGISwapChain1 Swap;
    public IDXGISwapChain2 Swap2;
    public ID2D1DeviceContext DC;
    public ID2D1DeviceContext3 DC3;
    ID2D1Bitmap1 target;
    IDCompositionTarget compTarget;
    IDCompositionVisual visual;
    public IntPtr Waitable;
    public int W, H;

    public Layer(IntPtr hwnd, int w, int h, bool waitable)
    {
        Hwnd = hwnd; W = Math.Max(1, w); H = Math.Max(1, h);
        var desc = new SwapChainDescription1
        {
            Width = (uint)W, Height = (uint)H, Format = Format.B8G8R8A8_UNorm, Stereo = false,
            SampleDescription = new SampleDescription(1, 0), BufferUsage = Usage.RenderTargetOutput, BufferCount = 2,
            Scaling = Scaling.Stretch, SwapEffect = SwapEffect.FlipSequential, AlphaMode = Vortice.DXGI.AlphaMode.Premultiplied,
            Flags = waitable ? SwapChainFlags.FrameLatencyWaitableObject : SwapChainFlags.None,
        };
        lock (Gfx.Lock)
        {
            Swap = Gfx.DxgiFactory.CreateSwapChainForComposition(Gfx.D3D, desc, null);
            if (waitable)
            {
                Swap2 = Swap.QueryInterface<IDXGISwapChain2>();
                Swap2.MaximumFrameLatency = 1;
                Waitable = Swap2.FrameLatencyWaitableObject;
            }
            DC = Gfx.D2D.CreateDeviceContext(DeviceContextOptions.None);
            DC3 = DC.QueryInterfaceOrNull<ID2D1DeviceContext3>();
            Bind();
            Gfx.DComp.CreateTargetForHwnd(hwnd, true, out compTarget).CheckError();
            visual = Gfx.DComp.CreateVisual();
            visual.SetContent(Swap);
            compTarget.SetRoot(visual);
            Gfx.DComp.Commit();
        }
    }

    void Bind()
    {
        using var surface = Swap.GetBuffer<IDXGISurface>(0);
        var bp = new BitmapProperties1(new PixelFormat(Format.B8G8R8A8_UNorm, D2DAlpha.Premultiplied), 96, 96,
            BitmapOptions.Target | BitmapOptions.CannotDraw);
        target = DC.CreateBitmapFromDxgiSurface(surface, bp);
        DC.Target = target;
    }

    public void Resize(int w, int h)
    {
        w = Math.Max(1, w); h = Math.Max(1, h);
        if (w == W && h == H) return;
        W = w; H = h;
        lock (Gfx.Lock)
        {
            DC.Target = null;
            target?.Dispose();
            Swap.ResizeBuffers(2, (uint)w, (uint)h, Format.B8G8R8A8_UNorm,
                Waitable != IntPtr.Zero ? SwapChainFlags.FrameLatencyWaitableObject : SwapChainFlags.None).CheckError();
            Bind();
        }
    }

    public void Present(int interval) => Swap.Present((uint)interval, PresentFlags.None);

    public void Dispose()
    {
        try
        {
            DC.Target = null; target?.Dispose(); DC3?.Dispose(); DC?.Dispose();
            visual?.Dispose(); compTarget?.Dispose(); Swap2?.Dispose(); Swap?.Dispose();
        }
        catch { }
    }
}

public static class Log
{
    static readonly object gate = new();
    public static string File;
    public static void Write(string s)
    {
        try { lock (gate) System.IO.File.AppendAllText(File, DateTime.Now.ToString("HH:mm:ss.fff ") + s + "\n"); } catch { }
    }
}
