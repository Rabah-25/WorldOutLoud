using System;
using System.IO;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

var files=Directory.GetFiles("quest/WorldOutLoud/Assets/WorldOutLoud","*.cs",SearchOption.AllDirectories);
int errors=0;
foreach(var file in files)
{
    var tree=CSharpSyntaxTree.ParseText(File.ReadAllText(file),new CSharpParseOptions(LanguageVersion.CSharp9),file);
    foreach(var diagnostic in tree.GetDiagnostics())
        if(diagnostic.Severity==DiagnosticSeverity.Error){Console.WriteLine(diagnostic);errors++;}
}
Console.WriteLine($"C#9 syntax checked: {files.Length} files; errors: {errors}. Unity API type checking NOT-RUN.");
return errors==0?0:1;
