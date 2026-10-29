// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLSubtitles.h"

#include "Internationalization/Regex.h"

namespace ISLSubtitles
{
	namespace
	{
		/** "HH:MM:SS,mmm" to seconds; 0 if Text holds no timestamp. */
		double ParseTimestamp(const FString& Text)
		{
			static const FRegexPattern Pattern(TEXT("(\\d{2}):(\\d{2}):(\\d{2}),(\\d{3})"));
			FRegexMatcher Matcher(Pattern, Text);
			if (!Matcher.FindNext())
			{
				return 0.0;
			}
			return FCString::Atoi(*Matcher.GetCaptureGroup(1)) * 3600.0
				+ FCString::Atoi(*Matcher.GetCaptureGroup(2)) * 60.0
				+ FCString::Atoi(*Matcher.GetCaptureGroup(3))
				+ FCString::Atoi(*Matcher.GetCaptureGroup(4)) / 1000.0;
		}
	}

	TArray<FISLSubtitle> ParseSrt(const FString& Content)
	{
		TArray<FString> Blocks;
		Content.Replace(TEXT("\r\n"), TEXT("\n")).TrimStartAndEnd().ParseIntoArray(Blocks, TEXT("\n\n"));

		TArray<FISLSubtitle> Subtitles;
		for (const FString& Block : Blocks)
		{
			TArray<FString> Lines;
			Block.TrimStartAndEnd().ParseIntoArray(Lines, TEXT("\n"), false);
			if (Lines.Num() < 2)
			{
				continue;
			}

			const int32 TimestampLine = Lines.IndexOfByPredicate([](const FString& Line) { return Line.Contains(TEXT("-->")); });
			if (TimestampLine == INDEX_NONE)
			{
				continue;
			}

			FString Start;
			FString End;
			Lines[TimestampLine].Split(TEXT("-->"), &Start, &End);
			const FString Text = FString::Join(TArrayView<const FString>(Lines).RightChop(TimestampLine + 1), TEXT(" ")).TrimStartAndEnd();
			if (Text.IsEmpty())
			{
				continue;
			}

			FISLSubtitle& Subtitle = Subtitles.AddDefaulted_GetRef();
			Subtitle.Start = ParseTimestamp(Start);
			Subtitle.End = ParseTimestamp(End);
			Subtitle.Text = Text;
			Text.ParseIntoArrayWS(Subtitle.Words);
		}
		return Subtitles;
	}

	FString ToSignName(const FString& Word)
	{
		FString SignName;
		for (const TCHAR Char : Word.ToLower())
		{
			if ((Char >= TEXT('a') && Char <= TEXT('z')) || (Char >= TEXT('0') && Char <= TEXT('9')))
			{
				SignName.AppendChar(Char);
			}
		}
		return SignName;
	}

	TArray<FISLScheduledSign> Schedule(TConstArrayView<FISLSubtitle> Subtitles, TFunctionRef<float(const FString&)> GetDuration)
	{
		TArray<FISLScheduledSign> Signs;
		for (int32 Index = 0; Index < Subtitles.Num(); ++Index)
		{
			const FISLSubtitle& Subtitle = Subtitles[Index];
			const int32 NumWords = Subtitle.Words.Num();
			if (NumWords == 0)
			{
				continue;
			}

			// A block may run on into the gap before the next one.
			const double BlockEnd = Subtitles.IsValidIndex(Index + 1) ? Subtitles[Index + 1].Start : Subtitle.End;
			const double Available = BlockEnd - Subtitle.Start;

			TArray<FString> Names;
			TArray<float> Durations;
			float TotalDuration = 0.f;
			for (const FString& Word : Subtitle.Words)
			{
				Names.Add(ToSignName(Word));
				const float Duration = GetDuration(Names.Last());
				Durations.Add(Duration > 0.f ? Duration : 1.f);
				TotalDuration += Durations.Last();
			}

			const float EffectiveDuration = TotalDuration - (NumWords - 1) * BlendTime;
			const float Speed = (EffectiveDuration <= 0.f || Available <= 0.0)
				? 1.f
				: FMath::Clamp(static_cast<float>(EffectiveDuration / Available), MinSpeed, MaxSpeed);

			double SendTime = Subtitle.Start;
			for (int32 Word = 0; Word < NumWords; ++Word)
			{
				Signs.Add({ Names[Word], SendTime, Speed, Index });
				SendTime += Durations[Word] / Speed - BlendTime;
			}
		}
		return Signs;
	}
}
