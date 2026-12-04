using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

namespace StealthTubeLauncher
{
    internal static class Program
    {
        [STAThread]
        private static void Main(string[] args)
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string pythonw = Path.Combine(baseDir, ".venv", "Scripts", "pythonw.exe");
            string appPy = Path.Combine(baseDir, "desktop", "app.py");

            if (!File.Exists(pythonw) || !File.Exists(appPy))
            {
                MessageBox.Show(
                    "Stream Society runtime files were not found in:\n" + baseDir,
                    "Stream Society",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }

            var psi = new ProcessStartInfo
            {
                FileName = pythonw,
                Arguments = "\"" + appPy + "\"",
                WorkingDirectory = baseDir,
                UseShellExecute = false,
                CreateNoWindow = true
            };

            try
            {
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "Failed to start Stream Society:\n" + ex.Message,
                    "Stream Society",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
            }
        }
    }
}
