using Avalonia;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Platform.Storage;
using System.IO;
using static Resouce_Pack_Utils.Logic.ReColor;

namespace Resouce_Pack_Utils.Views;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
    }

    private void BrowseFiles(object? sender, RoutedEventArgs e)
    {
        //This can also be applied for SaveFilePicker.
        var file = StorageProvider.OpenFilePickerWithResultAsync(new FilePickerOpenOptions()
        {
            Title = "Select Folder/File",
            AllowMultiple = true,
            FileTypeFilter = new[] {Files}
        }).Result;

        if (file.Files.Count.Equals(0)) return;
        //while (int i = 0; i <= file.Files.Count; i++)
        string FilePath = file.Files.GetEnumerator().Current.Path.LocalPath;
        
    }
    private readonly FilePickerFileType Files = new("Files") {
        Patterns = ["*.mcmeta", ".*tga", "*.txt", "*.jpg", "*.jpeg", "*.png", "*.json"],
        AppleUniformTypeIdentifiers = ["public.mcmeta", "public.tga", "public.plain-text", "public.jpeg", "public.png", "public.json"],
        MimeTypes = ["text/mcmeta", "application/mcmeta", "image/tga", "text/plain", "image/jpeg", "image/png", "application/json"]
    };

    private void BrowseFolder(object? sender, RoutedEventArgs e)
    {
        //This can also be applied for SaveFilePicker.
        var folder = StorageProvider.OpenFolderPickerAsync(new FolderPickerOpenOptions()
        {
            Title = "Select Folder/File",
            AllowMultiple = false
        }).Result;
        if (folder.Count.Equals(0)) return;
        string Path = folder.GetEnumerator().Current.Path.LocalPath;
        string[] wah = folder.GetEnumerator().Current.Path.Segments;
        FolderName.Text = wah.GetValue(wah.Length - 1).ToString().Replace("/", "");
    }

    // Old Main Window
    /*
             <TextBlock
            HorizontalAlignment="Center"
            Margin="0 15 0 0"
            FontSize="24"
            Text="Re-Coloring Menu"
            >
        </TextBlock>

        <!-- Path Inputs Ment to be in one Row Sorted by the order so inputPath:{TextBox} button:clear button:Browse-->
        <DockPanel HorizontalAlignment="Center" Margin="5">
            <TextBlock VerticalAlignment="Center" Margin="5" FontWeight="DemiBold" FontSize="18.5"> Input Path: </TextBlock>
            <TextBox Name="inputPath" Margin="5" Width="400" PlaceholderText="Enter input path (e.g., Images and Directories)"/>
            <Button Margin="5" Content="Clear" Click="ClearInput"/>
            <Button Margin="5" Content="Browse" Click="BrowseFiles"/>
        </DockPanel>
        
        <!-- Re-Coloring Options-->
        <StackPanel>
            <DockPanel HorizontalAlignment="Center" Margin="5 5 0 5">
                <TextBlock VerticalAlignment="Center" FontWeight="DemiBold" FontSize="18.5"> Re-Coloring: </TextBlock>
                <Button Margin="5" Content="Gen Pallet" Click="GenPallet"/>
                <ComboBox Margin="5" AutoScrollToSelectedItem="True" PlaceholderText="Select Presets" ItemsSource="">
                    <!--MenuItem Bellow is ment to be a kind of button-->
                    <Button Content="New Preset File" Click="NewPreset"/>
                </ComboBox>
                <ComboBox  Margin="5" PlaceholderText="Select Color Pallet">
                    <Button Content="Set new Color Pallet"/>
                </ComboBox >
                <Button Margin="5" Content="ReColor"/>
                <Button Margin="5" Content="Batch ReColor"/>
            </DockPanel>
            <DockPanel HorizontalAlignment="Center" Margin="5 0 5 5">
                <TextBox AcceptsReturn="True" Width="350" MaxHeight="100" PlaceholderText="Base Color Pallet"/>
                <TextBlock VerticalAlignment="Center" Margin="5" FontWeight="SemiBold"> ==> To ==> </TextBlock>
                <TextBox AcceptsReturn="True" Width="350" MaxHeight="100" PlaceholderText="Replacment Color Pallet"/>
            </DockPanel>
        </StackPanel>


    cs code: 
        private void ClearInput(object? sender, RoutedEventArgs e)
    {
        inputPath.Clear();
        // Tell the user the input was cleared
    }



    private void NewPreset(object? sender, RoutedEventArgs e)
    {
        var file = StorageProvider.OpenFilePickerWithResultAsync(new FilePickerOpenOptions()
        {
            Title = "Select Folder/File",
            AllowMultiple = false,
            FileTypeFilter = new[] { FilePickerFileTypes.Json }
        }).Result;
        if (file.Files.Count.Equals(0)) return;
        ReColoring.AddPreset(file.Files.GetEnumerator().Current.Path.LocalPath);
    }

    private void GenPallet(object? sender, RoutedEventArgs e)
    {
        string? path = inputPath.Text;
        if (path == null) return;
        generate_color_pallets.generate_color_palettes(path);
    }

     
     
     */
}