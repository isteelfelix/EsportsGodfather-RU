using System.IO;
using System.Linq;
using Mod;
using UnityEngine;
using Utility.GameSystem.LocalizationSystem;
using Utility.SettingSystem;

namespace RUmod
{
    public sealed class MyModScript : ModScrptBase
    {
        private string xmlPath;

        public override void OnModInit(ModInitContext context)
        {
            xmlPath = Path.Combine(context.Mod.Dir.FullName, "Localization", "English", "EnglishFGUI.xml");
        }

        public override void OnSettingObjectLoaded(SettingObjectLoadedContext context)
        {
            var english = context.GetObjects<LanguagePackSettingObject>()
                                 .FirstOrDefault(pack => pack.Key == "English");
            if (english == null || !File.Exists(xmlPath))
            {
                Debug.LogWarning("[RU Mod] English pack or interface file unavailable: " + xmlPath);
                return;
            }
            english.fairyGuiXml = File.ReadAllText(xmlPath);
            var version = typeof(MyModScript).Assembly.GetName().Version.ToString(3);
            Debug.Log($"[RU Mod] {version} loaded {xmlPath}");
        }
    }
}
