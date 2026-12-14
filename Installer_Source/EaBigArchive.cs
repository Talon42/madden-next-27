using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

// Variable-length-directory BIGF/BIG4. Layout references:
// https://github.com/OpenSAGE/Docs/blob/master/file-formats/big/index.rst
// https://github.com/bfut/unvivtool/blob/main/libnfsviv.h
internal static class EaBigArchive
{
    private const int HeaderLength = 16;
    private const int MaxEntries = 1000000;
    private const int MaxNameBytes = 260;

    private sealed class Entry
    {
        public long DirectoryOffset, Offset, Size;
        public string Path;
    }

    internal static bool IsBig(string file)
    {
        using (var stream = File.OpenRead(file))
        {
            var bytes = new byte[4];
            if (stream.Read(bytes, 0, bytes.Length) != bytes.Length) return false;
            return IsBig(bytes);
        }
    }

    private static bool IsBig(byte[] bytes)
    {
        return bytes[0] == 'B' && bytes[1] == 'I' && bytes[2] == 'G' &&
            (bytes[3] == 'F' || bytes[3] == '4');
    }

    internal static void Replace(string file, string target, string asset, string resultHash, Func<string, string> canonicalEntry)
    {
        string wanted = canonicalEntry(target);
        string temp = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(file), ".madden-big-" + Guid.NewGuid().ToString("N") + ".tmp");
        try
        {
            using (var source = File.OpenRead(file))
            using (var replacement = File.OpenRead(asset))
            using (var reader = new BinaryReader(source, Encoding.UTF8, true))
            {
                if (replacement.Length == 0) throw new InvalidDataException("BIG replacement members must be nonempty.");
                var header = reader.ReadBytes(HeaderLength);
                if (header.Length != HeaderLength || !IsBig(header) || source.Length > UInt32.MaxValue)
                    throw new InvalidDataException("Invalid BIGF/BIG4 header.");
                uint sizeLe = Read32(header, 4, true), sizeBe = Read32(header, 4, false);
                if (sizeLe != source.Length && sizeBe != source.Length)
                    throw new InvalidDataException("BIG declared and physical file sizes disagree.");
                // Some tools use different byte orders for this field. Preserve the observed encoding.
                bool littleEndian = sizeLe == source.Length && (sizeBe != source.Length || header[3] == '4');
                uint count = Read32(header, 8, false), directoryEnd = Read32(header, 12, false);
                if (directoryEnd < HeaderLength || directoryEnd > source.Length ||
                    count > MaxEntries || count > (directoryEnd - HeaderLength) / 10)
                    throw new InvalidDataException("Invalid BIG directory bounds or entry count.");

                var entries = new List<Entry>();
                var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                Entry selected = null;
                for (int i = 0; i < count; i++)
                {
                    long position = source.Position;
                    if (position > directoryEnd - 10)
                        throw new InvalidDataException("BIG directory ends inside an entry.");
                    byte[] fields = reader.ReadBytes(8);
                    var entry = new Entry { DirectoryOffset = position, Offset = Read32(fields, 0, false), Size = Read32(fields, 4, false) };
                    entry.Path = canonicalEntry(ReadName(reader, directoryEnd));
                    if (!names.Add(entry.Path))
                        throw new InvalidDataException("Duplicate BIG entry: " + entry.Path);
                    if (entry.Offset < directoryEnd || entry.Offset > source.Length || entry.Size > source.Length - entry.Offset)
                        throw new InvalidDataException("BIG entry outside data region: " + entry.Path);
                    entries.Add(entry);
                    if (StringComparer.OrdinalIgnoreCase.Equals(entry.Path, wanted)) selected = entry;
                }
                if (selected == null) throw new InvalidDataException("Missing BIG entry: " + wanted);
                foreach (string name in names)
                    for (int slash = name.IndexOf('/'); slash >= 0; slash = name.IndexOf('/', slash + 1))
                        if (names.Contains(name.Substring(0, slash)))
                            throw new InvalidDataException("BIG file/directory collision: " + name);

                long end = directoryEnd, previousOffset = -1, alignment = 32768;
                foreach (var entry in entries.OrderBy(e => e.Offset))
                {
                    if (entry.Offset < end || entry.Offset == previousOffset)
                        throw new InvalidDataException("Overlapping or aliased BIG entry: " + entry.Path);
                    end = entry.Offset + entry.Size;
                    previousOffset = entry.Offset;
                    while (entry.Offset % alignment != 0) alignment /= 2;
                }

                // Splice one member, preserving existing gaps/trailer. Round the size delta up
                // to the inferred common entry alignment so every moved offset stays aligned.
                long delta = replacement.Length - selected.Size;
                long pad = (alignment - (delta % alignment + alignment) % alignment) % alignment;
                long shift = delta + pad;
                long newLength = source.Length + shift;
                if (replacement.Length > UInt32.MaxValue || newLength > UInt32.MaxValue)
                    throw new InvalidDataException("Replacement exceeds BIG's 32-bit size limit.");

                var buffer = new byte[65536];
                using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    source.Position = 0;
                    CopyBytes(source, output, selected.Offset, buffer);
                    CopyBytes(replacement, output, replacement.Length, buffer);
                    Array.Clear(buffer, 0, buffer.Length);
                    output.Write(buffer, 0, (int)pad);
                    source.Position = selected.Offset + selected.Size;
                    CopyBytes(source, output, source.Length - source.Position, buffer);
                    output.Position = 4;
                    Write32(output, newLength, littleEndian);
                    foreach (var entry in entries)
                    {
                        if (entry == selected)
                        {
                            output.Position = entry.DirectoryOffset + 4;
                            Write32(output, replacement.Length, false);
                        }
                        else if (entry.Offset > selected.Offset)
                        {
                            output.Position = entry.DirectoryOffset;
                            Write32(output, entry.Offset + shift, false);
                        }
                    }
                    output.Flush(true);
                }
            }
            if (!String.Equals(ModOperations.HashFile(temp), resultHash, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("BIG output does not match the declared SHA-256; original archive unchanged.");
            File.Replace(temp, file, null);
        }
        finally
        {
            if (File.Exists(temp)) File.Delete(temp);
        }
    }

    private static string ReadName(BinaryReader reader, long directoryEnd)
    {
        var name = new List<byte>();
        while (reader.BaseStream.Position < directoryEnd && name.Count < MaxNameBytes)
        {
            byte value = reader.ReadByte();
            if (value == 0) return new UTF8Encoding(false, true).GetString(name.ToArray());
            name.Add(value);
        }
        throw new InvalidDataException("Unterminated or overlong BIG entry path.");
    }

    private static uint Read32(byte[] bytes, int offset, bool littleEndian)
    {
        uint value = 0;
        for (int i = 0; i < 4; i++)
            value = (value << 8) | bytes[offset + (littleEndian ? 3 - i : i)];
        return value;
    }

    private static void Write32(Stream output, long integer, bool littleEndian)
    {
        uint value = checked((uint)integer);
        for (int i = 0; i < 4; i++)
            output.WriteByte((byte)(value >> ((littleEndian ? i : 3 - i) * 8)));
    }

    private static void CopyBytes(Stream source, Stream output, long count, byte[] buffer)
    {
        while (count > 0)
        {
            int read = source.Read(buffer, 0, (int)Math.Min(buffer.Length, count));
            if (read == 0) throw new EndOfStreamException("BIG member ended unexpectedly.");
            output.Write(buffer, 0, read);
            count -= read;
        }
    }
}
