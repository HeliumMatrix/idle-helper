// Factory Balancing Calculator - C++/Qt portable self-extractor launcher (own code, MIT).
// A zip payload is appended after this compiled stub, separated by an ASCII marker.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;

class Program
{
    static readonly byte[] Marker = Encoding.ASCII.GetBytes("<<<FBC-CPP-ZIP-V1>>>");

    static int FindMarker(byte[] data)
    {
        for (int i = data.Length - Marker.Length; i >= 0; i--)
        {
            bool ok = true;
            for (int j = 0; j < Marker.Length; j++)
            {
                if (data[i + j] != Marker[j]) { ok = false; break; }
            }
            if (ok) return i;
        }
        return -1;
    }

    [STAThread]
    static int Main(string[] args)
    {
        try
        {
            string self = Assembly.GetExecutingAssembly().Location;
            byte[] all = File.ReadAllBytes(self);
            int pos = FindMarker(all);
            if (pos < 0) throw new InvalidDataException("Installer payload marker not found.");
            int start = pos + Marker.Length;
            int len = all.Length - start;
            if (len <= 0) throw new InvalidDataException("Installer payload is empty.");

            string hash;
            using (SHA256 sha = SHA256.Create())
            {
                byte[] digest = sha.ComputeHash(all, start, len);
                hash = BitConverter.ToString(digest).Replace("-", "").Substring(0, 12).ToLowerInvariant();
            }
            string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "FactoryBalancingCalculator", "cpp-portable-" + hash);
            string exe = Path.Combine(root, "\u914d\u5e73\u8ba1\u7b97\u5668.exe");
            string ready = Path.Combine(root, ".ready");
            if (!(File.Exists(ready) && File.Exists(exe)))
            {
                if (Directory.Exists(root)) Directory.Delete(root, true);
                Directory.CreateDirectory(root);
                string rootFull = Path.GetFullPath(root);
                using (MemoryStream ms = new MemoryStream(all, start, len, false))
                using (ZipArchive zip = new ZipArchive(ms, ZipArchiveMode.Read, false, Encoding.UTF8))
                {
                    foreach (ZipArchiveEntry entry in zip.Entries)
                    {
                        string rel = entry.FullName.Replace('/', Path.DirectorySeparatorChar);
                        string dest = Path.GetFullPath(Path.Combine(rootFull, rel));
                        if (!dest.StartsWith(rootFull + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                            throw new InvalidDataException("Unsafe path in payload: " + entry.FullName);
                        if (entry.FullName.EndsWith("/"))
                        {
                            Directory.CreateDirectory(dest);
                            continue;
                        }
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));
                        using (Stream src = entry.Open())
                        using (FileStream dst = File.Create(dest))
                        {
                            src.CopyTo(dst);
                        }
                    }
                }
                File.WriteAllText(ready, hash);
            }
            if (args.Length > 0 && args[0] == "--extract-only")
            {
                return 0;
            }
            if (args.Length > 0 && args[0] == "--where")
            {
                Console.WriteLine(root);
                return 0;
            }
            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = exe;
            psi.WorkingDirectory = root;
            psi.UseShellExecute = false;
            foreach (string a in args) psi.Arguments += (psi.Arguments.Length == 0 ? "" : " ") + a;
            Process.Start(psi);
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show("\u542f\u52a8\u5931\u8d25\uff1a" + ex.Message, "\u914d\u5e73\u8ba1\u7b97\u5668", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
