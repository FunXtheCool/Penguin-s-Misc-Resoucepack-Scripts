using ImageMagick;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using static Resouce_Pack_Utils.Logic.Utilities;

namespace Resouce_Pack_Utils.Logic
{
    internal class ReColor
    {
        public static class ReColoring
        {
            public static Dictionary<string, Dictionary<string, string[]>> Presets = [];

            // Putts Already Created Presets into a Dictionary/Memory for use in the ReColoring Process
            public static void PrepPresets(string path = "X:\\Git\\Penguin-s-Misc-Resoucepack-Scripts\\Resouce Pack Utils\\Resouce Pack Utils\\ColorPallets\\")
            {
                foreach (string file in Directory.GetFiles(path, "*.json"))
                {
                    string jsonContent = File.ReadAllText(file);
                    if (string.IsNullOrEmpty(jsonContent)) 
                    {
                        ErrorEventArgs errorArgs = new ErrorEventArgs(new Exception($"The file at {Path.GetFileName(file)} is empty or could not be read."));
                        continue; // Skip empty files
                    }
                    Dictionary<string, string[]> preset = DeserializePreset(jsonContent);
                    string KEY = Path.GetFileNameWithoutExtension(file);
                    if (Presets.ContainsKey(KEY)) preset.Remove(KEY);
                    Presets.Add(KEY, preset);
                }

                return;
            }
            public static void AddPreset(string path)
            {
                string jsonContent = File.ReadAllText(path);
                if (string.IsNullOrEmpty(jsonContent)) 
                {
                    ErrorEventArgs errorArgs = new ErrorEventArgs(new Exception($"The file at {Path.GetFileName(path)} is empty or could not be read."));
                    return; // Skip empty files
                }
                Dictionary<string, string[]> preset = DeserializePreset(jsonContent);
                string KEY = Path.GetFileNameWithoutExtension(path);
                if (Presets.ContainsKey(KEY)) preset.Remove(KEY);
                Presets.Add(KEY, preset);
            }

            private static Dictionary<string, string[]> DeserializePreset(string jsonContent)
            {
                JToken token = JToken.Parse(jsonContent);

                if (token is JObject dictionaryObject)
                {
                    return dictionaryObject.Properties().ToDictionary(
                        property => property.Name,
                        property => property.Value.ToObject<string[]>()
                            ?? throw new JsonSerializationException($"Preset '{property.Name}' does not contain a string array."));
                }

                if (token is JArray presetArray)
                {
                    Dictionary<string, string[]> preset = new();
                    foreach (JObject entry in presetArray.Children<JObject>())
                    {
                        string name = entry.Value<string>("Name")
                            ?? throw new JsonSerializationException("Preset entry is missing a Name value.");
                        string[] colors = entry["colormap"]?.ToObject<string[]>()
                            ?? throw new JsonSerializationException($"Preset '{name}' is missing a colormap array.");
                        preset.Add(name, colors);
                    }
                    return preset;
                }

                throw new JsonSerializationException("Preset JSON must contain an object or an array.");
            }
            public static void RecolorImage(string imagePath, string outputPath, string valuesInput, string[] valuesOutput)
            {
                MagickImage image = new(imagePath);
                //Steps:
                // 1. Load the image
                // 2. Cheak if image is indexed png, if so change the input values to the output values and save the image, then return (No need to check each pixel if it's indexed.)
                // 3. For each pixel in the image, check if its color is in the valuesInput
                // 4. If the color is found, replace it with the corresponding color from valuesOutput
                foreach (var pixel in image.GetPixels())
                {
                    var color = pixel.ToColor();
                }
            }
            public static void BatchRecolorImages(string inputDirectory, string outputDirectory, string valuesInput, string pressetsKey)
            {
                // TODO: Add error handling and asynchronous processing for better performance and user experience
                List<string> files = recursive_search(inputDirectory, @"\.png$");
                var selectedPreset = Presets.GetValueOrDefault(pressetsKey);

                foreach (string file in files)
                {
                    foreach (string preset in selectedPreset.Keys)
                    {
                        string fileName = preset + "_" + Path.GetFileName(file);
                        string outputFilePath = Path.Combine(outputDirectory, fileName);
                        RecolorImage(file, outputFilePath, valuesInput, selectedPreset.GetValueOrDefault(preset));
                    }
                }
            }
        }
        public static class generate_color_pallets
        {
            // Settings for generating color palettes
            readonly static string filetypes = @"\.png";

            public static void generate_color_palettes(string path, string suffix = "", string prefix = "", string jsonFileName = "")
            {
                // Generate a search pattern based on the provided prefix and suffix
                string SearchPattern = prefix + ".*" + suffix + filetypes;
                string[] files = recursive_search(path, SearchPattern).ToArray();

                // Collect color palettes from the found files then store them in a dictionary and save to a JSON file
                Dictionary<string, string[]> ColorPallets = new Dictionary<string, string[]>();
                ArrayList colorPallet2 = [];
                foreach (string file in files)
                {
                    string name = Path.GetFileNameWithoutExtension(file);
                    name = name.Replace(prefix ?? "", "").Replace(suffix ?? "", "").Trim();
                    string[] values = ExtractColorPallet(file);
                    
                    ColorPallets.Add(name, values);
                    
                    Preset entry = new()
                    {
                        Name = name,
                        colormap = values
                    };
                    colorPallet2.Add(entry);
                }

                ReColoring.Presets.Add("Generated_Palettes", ColorPallets);
                string json = JsonConvert.SerializeObject(colorPallet2, Formatting.Indented);
                // TODO: Truncate to the Last FolderName in the Path instead of the entire path for the JSON file name
                if (string.IsNullOrEmpty(jsonFileName)) jsonFileName = path + ".json";
                File.WriteAllText(".\\ColorPallets\\" + jsonFileName, json);

                return;
            }

            // Extracts unique colors from an image file and returns them as an ordered array of hex color strings
            private static string[] ExtractColorPallet(string file)
            {
                ArrayList Pallet = [];

                using (var image = new MagickImage(file))
                {
                    for (int y = 0; y < image.Height; y++)
                    {
                        for (int x = 0; x < image.Width; x++)
                        {
                            var color = GetColorFromPixel(image, x, y);
                            if (color is null) continue; // Skip if color extraction failed
                            if (!Pallet.Contains(color))
                            {
                                Pallet.Add(color);
                            }
                        }
                    }
                }

                return OrderColors(Pallet);
            }
            private static string GetColorFromPixel(MagickImage image, int x, int y)
            {
                var pixel = image.GetPixels().GetPixel(x, y);
                var color = pixel.ToColor();
                return $"#{color.R:X2}{color.G:X2}{color.B:X2}";
            }
            private static string[] OrderColors(ArrayList Pallet)
            {
                SortedList<double, string> luminanceSorted = new SortedList<double, string>();
                foreach (string color in Pallet)
                {
                    var rgb = Utilities.Color_Converters.HexToRGB(color);
                    var hsl = Utilities.Color_Converters.RGBToHSL(rgb[0], rgb[1], rgb[2]);
                    luminanceSorted.Add(hsl[2], color); // Use value (lightness) as key for sorting
                }
                return luminanceSorted.ToArray().Select(x => x.Value).ToArray();
            }

            // TODO: Implement Pallet Filler
            // Ment to fill pallets less then the largest pallet in the preset with repeated colors from the same pallet to match the largest pallet size
            // If possable, add dynamic color generation to fill the pallet with new colors based on the existing colors in the pallet
            private static string[] FillPallet(string[] pallet, int targetSize = 16)
            {
                if (pallet.Length >= targetSize) return pallet;
                List<string> filledPallet = new List<string>(pallet);
                while (filledPallet.Count < targetSize)
                {
                    filledPallet.AddRange(pallet);
                }
                return filledPallet.Take(targetSize).ToArray();
            }
        }

        // Struct to hold preset information
        struct Preset
        {
            public string Name;
            public string[] colormap;

        }
    }
}
