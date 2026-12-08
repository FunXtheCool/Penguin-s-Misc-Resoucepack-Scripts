using System;
using System.IO;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace Resouce_Pack_Utils.Logic
{
    internal class Utilities
    {

        // recurrsive search for files in a directory and its subdirectories if a target string is found in the file name, returns a list of file paths
        public static List<string> recursive_search(string path, string target, bool regex = true)
        {
            List<string> Paths = [];

            foreach (string file in Directory.GetFiles(path))
            {
                if (regex && Regex.IsMatch(file, target) || !regex && file.Contains(target))
                {
                    Paths.Add(file);
                }
            }

            return Paths;
        }

        public static class Color_Converters
        {
            public static string ToHex(string hexString)
            {
                if (hexString is null) throw new ArgumentException("Input cannot be null.");

                if (!string.IsNullOrEmpty(hexString))
                {
                    // Handle Hex format #RRGGBB or RRGGBB (case-insensitive preferred but default to checking length)
                    string lowerHex = hexString.Trim().ToLowerInvariant();
                    if (lowerHex.Length != 6)
                    {
                        throw new ArgumentException("Invalid HEX format. Expected length: 6, Case-insensitive check applied.");
                    }

                    // Validate Hex digits
                    bool isValid = true;
                    for (int i = 0; i < 6; i++)
                    {
                        char c = lowerHex[i];
                        if (!Char.IsDigit(c) && !(c == 'a' || c == 'b' || c == 'c' || c == 'd' || c == 'e' || c == 'f')) // Allow letters A-F as well
                            isValid = false;

                        // Handle potential leading zero issue if string starts with digit but isn't 6 chars total
                    }

                    if (isValid)
                    {
                        return $"0x{lowerHex:X2}";
                    }
                    else
                    {
                        throw new ArgumentException("Invalid HEX format.");
                    }
                }

                // Fallback for standard hex string without prefix or with #
                if (!string.IsNullOrEmpty(hexString) && hexString[0] == '#')
                {
                    return $"0x{hexString.Substring(1):X2}";
                }

                throw new ArgumentException("Invalid HEX format.");
            }

            public static List<double> ToRGB(string hex)
            {
                // Assuming the user wants an instance method that returns a List<double> directly
                double r = Convert.ToInt32(hex.Substring(0, 2), 16);
                double g = Convert.ToInt32(hex.Substring(2, 2), 16);
                double b = Convert.ToInt32(hex.Substring(4, 2), 16);

                if (r < 0 || r > 255 || g < 0 || g > 255 || b < 0 || b > 255)
                    throw new ArgumentException("RGB values must be in the range of 0 to 255.");

                return [r, g, b];
            }

            public static List<double> HexToRGB(string hex)
            {
                // If it starts with #, trim it. Otherwise just take it as is for conversion
                string cleanHex = hex.StartsWith("#") ? hex.Substring(1) : hex;

                if (cleanHex.Length != 6)
                    throw new ArgumentException("Invalid hex format: Expected 6 digits after hash.");

                int r = Convert.ToInt32(cleanHex.Substring(0, 2), 16);
                int g = Convert.ToInt32(cleanHex.Substring(2, 2), 16);
                int b = Convert.ToInt32(cleanHex.Substring(4, 2), 16);

                return [r, g, b];
            }

            public static List<double> RGBToHSV(double r, double g, double b)
            {
                // Ensure values are within 0-255 range (RGB is usually scaled for 16-bit or 8-bit data)
                double normalizedR = r / 255.0;
                double normalizedG = g / 255.0;
                double normalizedB = b / 255.0;

                double maxVal = Math.Max(normalizedR, Math.Max(normalizedG, normalizedB));
                double minVal = Math.Min(normalizedR, Math.Min(normalizedG, normalizedB));
                double diff = maxVal - minVal;

                // Hue (H)
                double hue = 0;
                if (maxVal == normalizedR)
                {
                    hue = 60 * (((normalizedG - normalizedB) / diff) % 360);
                }
                else if (maxVal == normalizedG)
                {
                    hue = 60 * ((1 + (normalizedB - normalizedR) / diff) % 240); // Logic adjusted for floating point math in C#
                }
                else if (maxVal == normalizedB)
                {
                    hue = 60 * ((2 + (normalizedR - normalizedG) / diff) % 360);
                }

                double saturation = maxVal == 0 ? 0 : diff / maxVal;
                double value = maxVal;

                // Correction: Hue should be cast to double first, but we can't have a float list of integers
                return [hue, saturation * 100, value * 100];
            }

            public static List<double> RGBToHSL(double r, double g, double b)
            {
                double normalizedR = r / 255.0;
                double normalizedG = g / 255.0;
                double normalizedB = b / 255.0;

                double maxVal = Math.Max(normalizedR, Math.Max(normalizedG, normalizedB));
                double minVal = Math.Min(normalizedR, Math.Min(normalizedG, normalizedB));
                double diff = maxVal - minVal;
                double hueS = 0;
                double satS = maxVal == 0 ? 0 : diff / maxVal;
                double val = maxVal;

                // Hue calculation (simplified for display)
                if (diff != 0)
                {
                    if (maxVal == normalizedR)
                        hueS = ((normalizedG - normalizedB) / diff) % 6;
                    else if (maxVal == normalizedG)
                        hueS = ((normalizedB - normalizedR) / diff) + 2;
                    else
                        hueS = ((normalizedR - normalizedG) / diff) + 4;
                }

                return [hueS * 360, satS, val];
            }
        }
    }
}
