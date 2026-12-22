// The Bistro 2 - English Edition Setup.
// One self-contained EXE: reads the player's own copy of the Taiwanese release (the disc, a disc image, or an installed
// folder) and the publisher's free 2.1 update, checks every file against the patch's base list, writes the English build
// into a NEW folder, converts the three movies, and registers shortcuts, the game's registry values and an uninstaller
// (all per user). C# 5 (the .NET Framework 4.x csc.exe): no newer syntax.
//
// Command line (testing / scripting):
//   setup.exe /source <path> [/update <bistro2.exe>] /target <path> /quiet [/desktop] [/nostartmenu] [/keepmovie]
//             [/log <file>]
//   setup.exe /uninstall [/dir <install folder>] [/quiet] [/log <file>]
// Exit codes: 0 ok, 1 failed, 2 bad arguments.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("The Bistro 2 - English Edition Setup")]
[assembly: AssemblyProduct("The Bistro 2 - English Edition")]
[assembly: AssemblyDescription("Installs the English fan translation of The Bistro 2 from your own copy of the game")]
[assembly: AssemblyCompany("The Bistro 2 English fan translation")]
[assembly: AssemblyCopyright("Fan translation; game (c) PSD")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

namespace BistroSetup
{
    public class SetupError : Exception { public SetupError(string m) : base(m) { } }

    public static class App
    {
        public const string Title = "The Bistro 2 - English Edition Setup";
        public const string Product = "The Bistro 2 - English Edition";
        public const string Version = "1.0.0";
        // Default install folder: %LOCALAPPDATA%\Programs\<DefaultFolderName>.
        public const string DefaultFolderName = "The Bistro 2 English";
        public const string SuggestedTarget = @"C:\Games\The Bistro 2 English";   // offered when the default is unusable
        public const int MaxTargetLength = 150;          // the 1999 ANSI game builds longer paths from it
        public const string GameExe = "bistro2.exe";
        public const string UninstallExe = "Uninstall.exe";
        public const string RecordFile = "Uninstall.dat";
        public const string ReadMe = "Readme.txt";      // player notes (tools/b2/Readme.txt)
        public const string Manual = "Manual.html";     // player's manual, written by tools/b2/release.py (a new file in the patch)
        public const string RecordHeader = "The Bistro 2 - English Edition install record v1";
        public const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\TheBistro2English";
        public const string PsdKey = @"Software\PSD";
        public const string GameKey = @"Software\PSD\The Bistro 2";   // = string 57344 of our bistro2.exe
        public const string ShortcutName = "The Bistro 2 (English).lnk";
        public const string ManualShortcutName = "The Bistro 2 Manual.lnk";
        // the disc's own program (version 2.0); the English edition is built on the 2.1 update
        public const long UpdateSize = 901632, DiscExeSize = 902656;
        public const string DiscExeSha = "5212c3e02c1652b44eecae1b964192e606741a8f4244b5ab50803de8b5345a7d";

        public static string DefaultTarget
        {
            get
            {
                return Path.Combine(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                                 "Programs"), DefaultFolderName);
            }
        }
    }

    // ---------------------------------------------------------------- utilities
    public static class Util
    {
        public static string Hex(byte[] b)
        {
            StringBuilder sb = new StringBuilder(b.Length * 2);
            foreach (byte x in b) sb.Append(x.ToString("x2"));
            return sb.ToString();
        }

        public static byte[] FromHex(string s)
        {
            byte[] b = new byte[s.Length / 2];
            for (int i = 0; i < b.Length; i++) b[i] = (byte)(Nib(s[2 * i]) << 4 | Nib(s[2 * i + 1]));
            return b;
        }

        static int Nib(char c) { return c <= '9' ? c - '0' : (c | 0x20) - 'a' + 10; }

        public static string Sha(byte[] b)
        {
            HashAlgorithm h;
            try { h = new SHA256Cng(); } catch (Exception) { h = SHA256.Create(); }
            using (h) return Hex(h.ComputeHash(b));
        }

        public static string N(long n) { return n.ToString("#,0"); }

        public static string Local(string rel) { return rel.Replace('/', '\\'); }

        public static byte[] ReadAll(Stream s)
        {
            using (MemoryStream m = new MemoryStream()) { s.CopyTo(m); return m.ToArray(); }
        }

        public static bool IsUnder(string path, string dir)
        {
            string p = Path.GetFullPath(path).TrimEnd('\\') + "\\", d = Path.GetFullPath(dir).TrimEnd('\\') + "\\";
            return p.StartsWith(d, StringComparison.OrdinalIgnoreCase);
        }
    }

    // ---------------------------------------------------------------- the patch (bistro-english-patch/1)
    public class FileOp
    {
        public string Name, OrigSha, NewSha;
        public int Size;
        public int[][] Copies;
        public List<KeyValuePair<int, byte[]>> Runs;

        public static FileOp From(Dictionary<string, object> d, FileOp f)
        {
            f.Name = (string)d["name"];
            f.OrigSha = d.ContainsKey("orig_sha256") ? d["orig_sha256"] as string : null;
            f.NewSha = (string)d["new_sha256"];
            f.Size = Convert.ToInt32(d["size"]);
            object[] cp = (object[])d["copies"];
            f.Copies = new int[cp.Length][];
            for (int i = 0; i < cp.Length; i++)
            {
                object[] c = (object[])cp[i];
                f.Copies[i] = new int[] { Convert.ToInt32(c[0]), Convert.ToInt32(c[1]), Convert.ToInt32(c[2]) };
            }
            f.Runs = new List<KeyValuePair<int, byte[]>>();
            foreach (object o in (object[])d["runs"])
            {
                object[] r = (object[])o;
                f.Runs.Add(new KeyValuePair<int, byte[]>(Convert.ToInt32(r[0]), Util.FromHex((string)r[1])));
            }
            return f;
        }

        public byte[] Rebuild(byte[] data)
        {
            byte[] buf = new byte[Size];
            foreach (int[] c in Copies) Buffer.BlockCopy(data, c[1], buf, c[0], c[2]);
            foreach (KeyValuePair<int, byte[]> r in Runs) Buffer.BlockCopy(r.Value, 0, buf, r.Key, r.Value.Length);
            return buf;
        }
    }

    public class BaseFile
    {
        public string Path, Sha;
        public long Size;
    }

    public class PatchData
    {
        public string Label;
        public List<BaseFile> Base = new List<BaseFile>();
        public Dictionary<string, FileOp> Files = new Dictionary<string, FileOp>(StringComparer.OrdinalIgnoreCase);
        public long TotalSize;

        public static PatchData Load()
        {
            Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("patch.json.gz");
            if (s == null) throw new SetupError("this Setup has no patch inside (build it with tools/b2/release.py)");
            string json;
            using (GZipStream gz = new GZipStream(s, CompressionMode.Decompress))
                json = Encoding.UTF8.GetString(Util.ReadAll(gz));
            JavaScriptSerializer js = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            Dictionary<string, object> d = (Dictionary<string, object>)js.DeserializeObject(json);
            if ((string)d["format"] != "bistro-english-patch/1") throw new SetupError("unknown patch format");
            PatchData p = new PatchData();
            p.Label = d["label"] as string;
            foreach (object o in (object[])d["base"])
            {
                object[] r = (object[])o;
                BaseFile b = new BaseFile { Path = (string)r[0], Size = Convert.ToInt64(r[1]), Sha = (string)r[2] };
                p.Base.Add(b);
            }
            foreach (object o in (object[])d["files"])
            {
                FileOp f = FileOp.From((Dictionary<string, object>)o, new FileOp());
                p.Files[f.Name] = f;
            }
            foreach (BaseFile b in p.Base)
            {
                FileOp f;
                p.TotalSize += p.Files.TryGetValue(b.Path, out f) ? f.Size : b.Size;
            }
            foreach (FileOp f in p.Files.Values) if (f.OrigSha == null) p.TotalSize += f.Size;
            return p;
        }

        public BaseFile Find(string path)
        {
            foreach (BaseFile b in Base) if (string.Equals(b.Path, path, StringComparison.OrdinalIgnoreCase)) return b;
            return null;
        }
    }

    // ---------------------------------------------------------------- the player's copy
    public abstract class Item
    {
        public string Where;          // for messages
        public long Size;
        public abstract byte[] Read();
    }

    public class DiskItem : Item
    {
        public string FilePath;
        public override byte[] Read() { return File.ReadAllBytes(FilePath); }
    }

    public class ImageItem : Item
    {
        public DiscImage Image;
        public DiscEntry Entry;
        public override byte[] Read()
        {
            byte[] b = Image.Read(Entry.Sector, Entry.Size);
            if (b == null) throw new SetupError("Can't read " + Where + ".");
            return b;
        }
    }

    // Finds and checks every base file in whatever the player pointed at: a folder (searched recursively), a disc image, or
    // the game's program in an installed copy; plus the 2.1 update. Files are recognised by size + SHA-256 alone, so it
    // doesn't matter what they are called (disc images and unpackers spell some of the names differently).
    public class SourceSet : IDisposable
    {
        public Dictionary<string, Item> Found = new Dictionary<string, Item>(StringComparer.OrdinalIgnoreCase);
        public List<string> Problems = new List<string>();
        public List<string> Notes = new List<string>();
        public List<string> Roots = new List<string>();      // folders we read from (never written to)
        public bool Complete, NeedsUpdate;
        public string Summary;
        readonly List<DiscImage> images = new List<DiscImage>();

        public void Dispose() { foreach (DiscImage i in images) i.Dispose(); images.Clear(); }

        static bool HasExt(string path, params string[] exts)
        {
            return Array.IndexOf(exts, Path.GetExtension(path).ToLowerInvariant()) >= 0;
        }

        static bool IsImageName(string path) { return HasExt(path, ".img", ".bin", ".iso", ".mdf"); }
        static bool IsArchiveName(string path) { return HasExt(path, ".rar", ".zip", ".7z"); }

        static IEnumerable<string> Walk(string dir, int depth)
        {
            string[] files, dirs;
            try { files = Directory.GetFiles(dir); dirs = Directory.GetDirectories(dir); }
            catch (Exception) { yield break; }
            foreach (string f in files) yield return f;
            if (depth <= 0) yield break;
            foreach (string d in dirs)
            {
                try { if ((File.GetAttributes(d) & FileAttributes.ReparsePoint) != 0) continue; }
                catch (Exception) { continue; }
                foreach (string f in Walk(d, depth - 1)) yield return f;
            }
        }

        public static SourceSet Scan(string input, string update, PatchData patch, Action<string> status)
        {
            SourceSet s = new SourceSet();
            try { s.DoScan(input, update, patch, status); }
            catch (Exception) { s.Dispose(); throw; }
            return s;
        }

        // The files to look at for what the player chose.
        List<string> Candidates(string input, string update)
        {
            List<string> files = new List<string>();
            if (File.Exists(input))
            {
                string name = Path.GetFileName(input), dir = Path.GetDirectoryName(input);
                if (IsArchiveName(input))
                    throw new SetupError(name + " is an archive. Extract it first (for example with 7-Zip), " +
                                         "then choose the disc image or the extracted folder.");
                if (IsImageName(input))
                {
                    files.Add(input);
                    foreach (string f in Walk(dir, 0)) if (HasExt(f, ".exe")) files.Add(f);      // the update next to it
                }
                else if (HasExt(input, ".ccd", ".cue", ".sub")) files.AddRange(Walk(dir, 0));
                else if (name.Equals(App.GameExe, StringComparison.OrdinalIgnoreCase)) files.AddRange(Walk(dir, 8));
                else throw new SetupError(name + " is not a disc image or the game's program.\r\n" + Expected());
                Roots.Add(dir);
            }
            else if (Directory.Exists(input)) { files.AddRange(Walk(input, 8)); Roots.Add(input); }
            else throw new SetupError("Not found: " + input);
            if (update != null)
            {
                if (Directory.Exists(update)) files.AddRange(Walk(update, 1));
                else if (!File.Exists(update)) throw new SetupError("Not found: " + update);
                else if (IsArchiveName(update))
                    throw new SetupError(Path.GetFileName(update) + " is an archive. Extract it first, then choose bistro2.exe.");
                else files.Add(update);
            }
            return files;
        }

        void DoScan(string input, string update, PatchData patch, Action<string> status)
        {
            input = Path.GetFullPath(input.Trim().Trim('"'));
            update = (update ?? "").Trim().Trim('"');
            List<string> files = Candidates(input, update.Length == 0 ? null : Path.GetFullPath(update));

            HashSet<long> sizes = new HashSet<long>();
            foreach (BaseFile b in patch.Base) sizes.Add(b.Size);
            sizes.Add(App.DiscExeSize);
            List<Item> cands = new List<Item>();
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string f in files)
            {
                if (!seen.Add(f)) continue;
                long len;
                try { len = new FileInfo(f).Length; } catch (Exception) { continue; }
                if (IsImageName(f) && len > 20000000)
                {
                    status("Reading " + Path.GetFileName(f) + " ...");
                    DiscImage d = DiscImage.Open(f);
                    if (d == null) { Notes.Add(Path.GetFileName(f) + " is not a disc image Setup can read."); continue; }
                    images.Add(d);
                    foreach (DiscEntry e in d.Files)
                        if (sizes.Contains(e.Size))
                            cands.Add(new ImageItem { Image = d, Entry = e, Size = e.Size, Where = Path.GetFileName(f) + " > " + e.Path });
                }
                else if (sizes.Contains(len)) cands.Add(new DiskItem { FilePath = f, Size = len, Where = f });
            }

            Dictionary<string, Item> bySha = new Dictionary<string, Item>();
            int done = 0;
            foreach (Item it in cands)
            {
                if (done++ % 100 == 0) status("Checking the game files ... " + (done * 100L / cands.Count) + "%");
                string h;
                try { h = Util.Sha(it.Read()); } catch (Exception) { continue; }
                if (!bySha.ContainsKey(h)) bySha[h] = it;
            }
            List<BaseFile> missing = new List<BaseFile>();
            foreach (BaseFile b in patch.Base)
            {
                Item it;
                if (bySha.TryGetValue(b.Sha, out it)) Found[b.Path] = it;
                else missing.Add(b);
            }
            Complete = missing.Count == 0;
            if (Complete)
            {
                Summary = "All " + Util.N(patch.Base.Count) + " game files found and verified.";
                Notes.Clear();
                return;
            }
            if (Found.Count < patch.Base.Count / 10)
            {
                string arch = files.Find(IsArchiveName);
                throw new SetupError("The Bistro 2 was not found in " + input + "." +
                                     (arch != null ? " There is an archive here (" + Path.GetFileName(arch) + "): extract it first." : "") +
                                     "\r\n" + Expected());
            }
            NeedsUpdate = missing.Count == 1 && missing[0].Path.Equals(App.GameExe, StringComparison.OrdinalIgnoreCase);
            if (NeedsUpdate)
            {
                Summary = bySha.ContainsKey(App.DiscExeSha)
                    ? "Your copy is complete, but it is version 2.0. Setup also needs the publisher's free 2.1 update: a file called " +
                      "bistro2.exe, exactly 901,632 bytes. Choose it above, or put it in the same folder as your copy and choose your copy again."
                    : "The game's program must be the unmodified 2.1 update: a file called bistro2.exe, exactly 901,632 bytes. Choose it above.";
                return;
            }
            Summary = Util.N(missing.Count) + " of " + Util.N(patch.Base.Count) + " game files are missing or changed" +
                      (missing.Count > 8 ? " (first 8 listed)" : "") + ".";
            for (int i = 0; i < missing.Count && i < 8; i++) Problems.Add(Util.Local(missing[i].Path));
            if (File.Exists(Path.Combine(Roots[0], App.RecordFile)))
                Notes.Add("This looks like a folder where the English edition is already installed; pick your original copy instead.");
        }

        public static string Expected()
        {
            return "Expected: the Taiwanese release of Bistro 2 (Challenge the World, 1999): its disc, a disc image " +
                   "(.img, .bin or .iso), or an installed copy.";
        }

        // Look for a disc image and the update in the usual places (next to Setup, Downloads, Desktop, Documents).
        public static void AutoDetect(out string game, out string update)
        {
            game = null;
            update = null;
            List<string> roots = new List<string>();
            try { roots.Add(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location)); } catch (Exception) { }
            string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            roots.Add(Path.Combine(home, "Downloads"));
            roots.Add(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory));
            roots.Add(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments));
            Stopwatch sw = Stopwatch.StartNew();
            foreach (string r in roots)
            {
                if (string.IsNullOrEmpty(r) || !Directory.Exists(r)) continue;
                foreach (string f in Walk(r, 3))
                {
                    if (sw.ElapsedMilliseconds > 8000 || (game != null && update != null)) return;
                    long len;
                    try { len = new FileInfo(f).Length; } catch (Exception) { continue; }
                    if (update == null && len == App.UpdateSize && HasExt(f, ".exe")) update = f;
                    if (game != null || len < 150000000 || !IsImageName(f)) continue;
                    using (DiscImage d = DiscImage.Open(f))
                        if (d != null && d.Files.Exists(delegate(DiscEntry e) { return e.Path.Equals(@"PROGRAM\BISTRO2.EXE", StringComparison.OrdinalIgnoreCase); }))
                            game = f;
                }
            }
        }
    }

    // ---------------------------------------------------------------- install / uninstall
    public class Options
    {
        public bool StartMenu = true, Desktop = true, KeepMovie;
    }

    public static class Installer
    {
        public static string CheckTarget(string target, SourceSet src)
        {
            string hint = " Choose another folder, for example " + App.SuggestedTarget + ".";
            if (string.IsNullOrWhiteSpace(target)) return "Choose a folder to install to.";
            string full;
            try
            {
                if (!Path.IsPathRooted(target) || target.StartsWith(@"\\")) return "Choose a folder on a local drive, for example " + App.SuggestedTarget + ".";
                full = Path.GetFullPath(target.Trim()).TrimEnd('\\');
            }
            catch (Exception) { return "This is not a valid folder path." + hint; }
            Encoding ansi = Encoding.Default;
            byte[] ab = ansi.GetBytes(full);
            if (ansi.GetString(ab) != full)
                return "This folder path contains characters the 1999 game can't read on this PC (code page " +
                       ansi.CodePage + "), for example from your Windows user name." + hint;
            if (ab.Length > App.MaxTargetLength)
                return "This folder path is too long for the 1999 game (" + ab.Length + " characters; at most " +
                       App.MaxTargetLength + ")." + hint;
            if (full.Length <= 3) return "Don't install into the root of a drive." + hint;
            if (src != null)
                foreach (string r in src.Roots)
                {
                    string rd = Directory.Exists(r) ? r : Path.GetDirectoryName(r);
                    if (Util.IsUnder(rd, full) || (Util.IsUnder(full, rd) && HoldsGame(rd)))
                        return "Install into a new folder, outside your original copy of the game (" + rd + ").";
                }
            if (File.Exists(full)) return "A file with this name exists." + hint;
            if (Directory.Exists(full) && Directory.GetFileSystemEntries(full).Length > 0 && !IsOurInstall(full))
                return "This folder is not empty. Choose a new or empty folder.";
            try
            {
                string root = Path.GetPathRoot(full);
                DriveInfo di = new DriveInfo(root);
                if (!di.IsReady) return "Drive " + root + " is not ready.";
                // estimate before the patch is loaded is fine: the game is about 100 MB
                if (di.AvailableFreeSpace < 200L * 1024 * 1024) return "Not enough free space on " + root + " (about 200 MB needed).";
            }
            catch (Exception) { }
            return null;
        }

        // The game's own folder, as opposed to a download folder that just has the disc image in it.
        static bool HoldsGame(string dir) { return Directory.Exists(Path.Combine(dir, "BIS_DATA")) || Directory.Exists(Path.Combine(dir, "spot")); }

        public static bool IsOurInstall(string dir)
        {
            string rec = Path.Combine(dir, App.RecordFile);
            try { return File.Exists(rec) && File.ReadAllLines(rec)[0] == App.RecordHeader; }
            catch (Exception) { return false; }
        }

        public static string PreviousInstall()
        {
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(App.UninstallKey))
            {
                string loc = k == null ? null : k.GetValue("InstallLocation") as string;
                return loc != null && IsOurInstall(loc) ? loc : null;
            }
        }

        // Writes everything; on failure (or cancel) removes what a fresh install wrote. Returns warnings.
        public static List<string> Run(PatchData p, SourceSet src, string target, Options o, Action<string> say,
                                       Action<int> progress, Func<bool> cancelled)
        {
            List<string> warnings = new List<string>();
            string err = CheckTarget(target, src);
            if (err != null) throw new SetupError(err);
            target = Path.GetFullPath(target.Trim()).TrimEnd('\\');
            bool fresh = !IsOurInstall(target);
            List<string> written = new List<string>();
            List<string> createdDirs = new List<string>();
            long done = 0;
            try
            {
                if (!Directory.Exists(target)) { Directory.CreateDirectory(target); createdDirs.Add(target); }
                say("Installing the English edition ...");
                List<string> record = new List<string>();
                foreach (BaseFile b in p.Base)
                {
                    if (cancelled()) throw new SetupError("Setup was cancelled.");
                    Item it;
                    if (!src.Found.TryGetValue(b.Path, out it)) throw new SetupError(Util.Local(b.Path) + ": not in your copy.");
                    byte[] data = it.Read();
                    if (Util.Sha(data) != b.Sha) throw new SetupError(Util.Local(b.Path) + " changed while Setup was running (" + it.Where + ").");
                    FileOp f;
                    if (p.Files.TryGetValue(b.Path, out f))
                    {
                        data = f.Rebuild(data);
                        if (Util.Sha(data) != f.NewSha) throw new SetupError(Util.Local(b.Path) + ": the English file came out wrong.");
                    }
                    Write(target, b.Path, data, written, createdDirs);
                    record.Add(b.Path);
                    done += data.Length;
                    progress((int)(done * 60 / p.TotalSize));
                }
                foreach (FileOp f in p.Files.Values)
                {
                    if (f.OrigSha != null) continue;
                    byte[] data = f.Rebuild(null);
                    if (Util.Sha(data) != f.NewSha) throw new SetupError(f.Name + ": the English file came out wrong.");
                    Write(target, f.Name, data, written, createdDirs);
                    record.Add(f.Name);
                }

                HashSet<string> converted = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                for (int i = 0; !o.KeepMovie && i < MovieHook.Movies.Length; i++)
                {
                    if (cancelled()) throw new SetupError("Setup was cancelled.");
                    MovieHook.Movie m = MovieHook.Movies[i];
                    say("Converting the movies (" + (i + 1) + " of " + MovieHook.Movies.Length + ") ...");
                    string mv = Path.Combine(target, Util.Local(m.Path)), tmp = mv + ".new";
                    try
                    {
                        if (File.Exists(tmp)) File.Delete(tmp);
                        MovieHook.Convert(m, mv, tmp, delegate(int pc) { progress(60 + (m.From + pc * m.Share / 100) * 37 / 100); });
                        File.Copy(tmp, mv, true);
                        File.Delete(tmp);
                        converted.Add(m.Path);
                    }
                    catch (Exception ex)
                    {
                        try { if (File.Exists(tmp)) File.Delete(tmp); } catch (Exception) { }
                        warnings.Add("The movie " + Path.GetFileName(mv) + " could not be converted (" + ex.Message + "); the original file was installed.");
                    }
                }

                say("Checking the installed files ...");
                foreach (BaseFile b in p.Base)
                {
                    if (converted.Contains(b.Path)) continue;
                    FileOp f;
                    string want = p.Files.TryGetValue(b.Path, out f) ? f.NewSha : b.Sha;
                    if (Util.Sha(File.ReadAllBytes(Path.Combine(target, Util.Local(b.Path)))) != want)
                        throw new SetupError(Util.Local(b.Path) + ": the installed file does not match.");
                }
                progress(98);

                say("Creating the uninstaller and shortcuts ...");
                string self = Assembly.GetExecutingAssembly().Location;
                string un = Path.Combine(target, App.UninstallExe);
                if (!string.Equals(Path.GetFullPath(self), un, StringComparison.OrdinalIgnoreCase))
                {
                    if (File.Exists(un)) File.SetAttributes(un, FileAttributes.Normal);
                    File.Copy(self, un, true);
                    written.Add(un);
                }
                List<string> lines = new List<string>();
                lines.Add(App.RecordHeader);
                lines.Add("version=" + App.Version);
                foreach (string r in record) lines.Add("file=" + r);
                string recPath = Path.Combine(target, App.RecordFile);
                File.WriteAllLines(recPath, lines.ToArray(), Encoding.UTF8);
                written.Add(recPath);

                GameRegistry(target);
                string exe = Path.Combine(target, App.GameExe);
                if (o.StartMenu) Shortcuts.Create(StartMenuLink(), exe, target);
                else Shortcuts.Delete(StartMenuLink());
                string manual = Path.Combine(target, App.Manual);
                if (o.StartMenu && File.Exists(manual))
                    Shortcuts.Create(ManualLink(), manual, target, "The Bistro 2 - English Edition: player's manual", null);
                else Shortcuts.Delete(ManualLink());
                if (o.Desktop) Shortcuts.Create(DesktopLink(), exe, target);
                else Shortcuts.Delete(DesktopLink());
                RegisterUninstall(target, p.TotalSize);
                progress(100);
                say("Done.");
                return warnings;
            }
            catch (Exception)
            {
                if (fresh)
                {
                    foreach (string w in written) try { File.SetAttributes(w, FileAttributes.Normal); File.Delete(w); } catch (Exception) { }
                    RemoveEmptyDirs(target);
                }
                throw;
            }
        }

        static void Write(string target, string rel, byte[] data, List<string> written, List<string> dirs)
        {
            string dst = Path.Combine(target, Util.Local(rel));
            string d = Path.GetDirectoryName(dst);
            if (!Directory.Exists(d)) { Directory.CreateDirectory(d); dirs.Add(d); }
            if (File.Exists(dst)) File.SetAttributes(dst, FileAttributes.Normal);
            try { File.WriteAllBytes(dst, data); }
            catch (IOException ex) { throw new SetupError(Util.Local(rel) + ": can't write (" + ex.Message.TrimEnd('.') + "). Is the game running?"); }
            written.Add(dst);
        }

        public static string StartMenuLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), App.ShortcutName);
        }

        public static string ManualLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), App.ManualShortcutName);
        }

        public static string DesktopLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), App.ShortcutName);
        }

        // The game's own settings, as its original installer wrote them: its data folders ("%s" = the country) and the
        // opening-hours table, without which the month-end can crash.
        static readonly string[] Folders =
        {
            "BGM", @"SOUNDS\BGM", "CLEAN", "CLEAN", "COOK", @"PERSON\%s\COOK", "ENTRANCE", @"ITEM\%s\ENTRANCE",
            "EQUITEM", @"ITEM\%s\EQUITEM", "EVENT", @"EVENT\%s", "FLOOR", @"ITEM\%s\FLOOR", "MOVIE", "MOVIE",
            "ORNER", @"PERSON\Orner", "SAMPLE", "sample", "SE", @"SOUNDS\SE", "SPOT", "spot", "TABLEITEM", @"ITEM\%s\TABITEM",
            "UNIFORM", "UNIFORM", "VISITOR", @"PERSON\%s\VISITOR", "WAITER", @"PERSON\%s\WAITER", "WALL1", @"ITEM\%s\WALL1",
            "WALL2", @"ITEM\%s\WALL2", "MENU", @"menu\%s"
        };

        public static void GameRegistry(string target)
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(App.GameKey + @"\Directory"))
            {
                for (int i = 0; i < Folders.Length; i += 2)
                    k.SetValue(Folders[i], target + "\\" + Folders[i + 1], RegistryValueKind.String);
                k.SetValue("IMAGE", target + @"\IMAGE;" + target + @"\world", RegistryValueKind.String);
            }
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(App.GameKey + @"\time"))
            {
                k.SetValue("date", 7, RegistryValueKind.DWord);
                string[] t = { "070000 112959 30", "113000 135959 180", "140000 182959 40", "183000 215959 120",
                               "220000 235959 10", "000000 065959 1" };
                for (int i = 0; i < t.Length; i++) k.SetValue("time" + (i + 1), t[i], RegistryValueKind.String);
            }
        }

        static void RegisterUninstall(string target, long size)
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(App.UninstallKey))
            {
                string un = Path.Combine(target, App.UninstallExe);
                k.SetValue("DisplayName", App.Product);
                k.SetValue("DisplayVersion", App.Version);
                k.SetValue("Publisher", "The Bistro 2 English fan translation");
                k.SetValue("InstallLocation", target);
                k.SetValue("DisplayIcon", Path.Combine(target, App.GameExe) + ",0");
                k.SetValue("UninstallString", "\"" + un + "\" /uninstall");
                k.SetValue("QuietUninstallString", "\"" + un + "\" /uninstall /quiet");
                k.SetValue("InstallDate", DateTime.Now.ToString("yyyyMMdd"));
                k.SetValue("EstimatedSize", (int)(size / 1024 + 600), RegistryValueKind.DWord);
                k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
        }

        public static void RemoveEmptyDirs(string dir)
        {
            if (!Directory.Exists(dir)) return;
            foreach (string d in Directory.GetDirectories(dir)) RemoveEmptyDirs(d);
            try { if (Directory.GetFileSystemEntries(dir).Length == 0) Directory.Delete(dir); } catch (Exception) { }
        }

        // Removes our files, shortcuts, registry entries. Files the player made (saves) are kept. Returns a message.
        public static string Uninstall(string dir, Action<string> say)
        {
            dir = Path.GetFullPath(dir).TrimEnd('\\');
            if (!IsOurInstall(dir)) throw new SetupError(dir + " is not an install of " + App.Product + ".");
            string[] lines = File.ReadAllLines(Path.Combine(dir, App.RecordFile));
            List<string> files = new List<string>();
            foreach (string l in lines) if (l.StartsWith("file=")) files.Add(l.Substring(5));
            say("Removing the game files ...");
            foreach (string rel in files)
            {
                string f = Path.Combine(dir, Util.Local(rel));
                if (!Util.IsUnder(f, dir) || !File.Exists(f)) continue;
                try { File.SetAttributes(f, FileAttributes.Normal); File.Delete(f); }
                catch (IOException ex) { throw new SetupError("Can't remove " + Util.Local(rel) + " (" + ex.Message + "). Close the game and try again."); }
                string mt = f + ".new";
                if (File.Exists(mt)) File.Delete(mt);
            }
            string un = Path.Combine(dir, App.UninstallExe);
            try { if (File.Exists(un)) File.Delete(un); } catch (Exception) { }
            File.Delete(Path.Combine(dir, App.RecordFile));
            RemoveEmptyDirs(dir);
            Shortcuts.Delete(StartMenuLink());
            Shortcuts.Delete(ManualLink());
            Shortcuts.Delete(DesktopLink());
            Registry.CurrentUser.DeleteSubKeyTree(App.GameKey, false);
            bool empty;
            using (RegistryKey psd = Registry.CurrentUser.OpenSubKey(App.PsdKey))
                empty = psd != null && psd.SubKeyCount == 0 && psd.ValueCount == 0;
            if (empty) Registry.CurrentUser.DeleteSubKey(App.PsdKey, false);
            Registry.CurrentUser.DeleteSubKeyTree(App.UninstallKey, false);
            if (Directory.Exists(dir))
                return App.Product + " was removed. Files you created (such as saved games) were kept in " + dir + ".";
            return App.Product + " was removed.";
        }
    }

    // ---------------------------------------------------------------- shortcuts (IShellLinkW)
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    class ShellLinkCo { }

    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
    interface IShellLinkW
    {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int cch, IntPtr fd, int flags);
        void GetIDList(out IntPtr pidl);
        void SetIDList(IntPtr pidl);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetHotkey(out short k);
        void SetHotkey(short k);
        void GetShowCmd(out int c);
        void SetShowCmd(int c);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch, out int i);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, int r);
        void Resolve(IntPtr hwnd, int flags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
    }

    public static class Shortcuts
    {
        public static void Create(string lnk, string exe, string workDir)
        {
            Create(lnk, exe, workDir, "Play The Bistro 2 in English", exe);
        }

        // icon == null: the target's own icon (for a document, the icon of the program that opens it).
        public static void Create(string lnk, string target, string workDir, string description, string icon)
        {
            IShellLinkW l = (IShellLinkW)new ShellLinkCo();
            l.SetPath(target);
            l.SetWorkingDirectory(workDir);
            l.SetDescription(description);
            if (icon != null) l.SetIconLocation(icon, 0);
            Directory.CreateDirectory(Path.GetDirectoryName(lnk));
            ((System.Runtime.InteropServices.ComTypes.IPersistFile)l).Save(lnk, true);
            Marshal.ReleaseComObject(l);
        }

        public static void Delete(string lnk) { try { if (File.Exists(lnk)) File.Delete(lnk); } catch (Exception) { } }
    }
}
