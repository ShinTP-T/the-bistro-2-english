// The game's three movies are Indeo 3, which today's Windows can't play, and have Japanese lettering. Setup installs the
// original files, then writes converted copies (Microsoft Video 1, with the lettering in English) and swaps them in. If
// that fails, the original stays and Setup reports a warning; the install itself does not fail.
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using BistroEnglish.Video;

namespace BistroSetup
{
    public static class MovieHook
    {
        // Path: in the game folder, as in manifests/b2_tw_world.csv. From, Share: percent of the conversion time.
        public class Movie { public string Path; public int Frames, From, Share; }

        public static readonly Movie[] Movies =
        {
            new Movie { Path = "MOVIE/Open.avi", Frames = 58, From = 0, Share = 10 },
            new Movie { Path = "MOVIE/ABOUT.AVI", Frames = 280, From = 10, Share = 10 },
            new Movie { Path = "MOVIE/GREAT.AVI", Frames = 434, From = 20, Share = 80 }
        };

        static Dictionary<string, MovieEdit> edits;

        public static void Convert(Movie m, string srcPath, string dstPath, Action<int> progress)
        {
            if (edits == null)
                using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("movies.dat")) edits = MovieEdit.Load(s);
            MovieEdit edit = edits[System.IO.Path.GetFileName(srcPath).ToUpperInvariant()];
            MovieConvertResult r = IndeoMovieConverter.Convert(srcPath, dstPath, null, edit,
                delegate(int done, int total) { if (total > 0) progress((int)(done * 100L / total)); });
            if (r.VideoFrames != m.Frames || IndeoMovieConverter.IsIndeo3(dstPath))
                throw new InvalidDataException("the converted movie has " + r.VideoFrames + " frames, expected " + m.Frames);
        }
    }
}
