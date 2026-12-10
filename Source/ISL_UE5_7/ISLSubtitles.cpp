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
		// Blocks are found by their timestamp lines, so a missing blank line between two blocks does no harm.
		TArray<FString> Lines;
		Content.Replace(TEXT("\r\n"), TEXT("\n")).ParseIntoArray(Lines, TEXT("\n"), false);
		TArray<int32> Stamps;
		for (int32 Index = 0; Index < Lines.Num(); ++Index)
		{
			if (Lines[Index].Contains(TEXT("-->")))
			{
				Stamps.Add(Index);
			}
		}

		TArray<FISLSubtitle> Subtitles;
		for (int32 Block = 0; Block < Stamps.Num(); ++Block)
		{
			const int32 Stop = Stamps.IsValidIndex(Block + 1) ? Stamps[Block + 1] : Lines.Num();
			TArray<FString> Body;
			for (int32 Index = Stamps[Block] + 1; Index < Stop; ++Index)
			{
				FString Line = Lines[Index].TrimStartAndEnd();
				if (!Line.IsEmpty())
				{
					Body.Add(MoveTemp(Line));
				}
			}
			if (Stamps.IsValidIndex(Block + 1) && !Body.IsEmpty() && Body.Last().IsNumeric())
			{
				Body.Pop();		// the next block's number
			}
			if (Body.IsEmpty())
			{
				continue;
			}

			FString Start;
			FString End;
			Lines[Stamps[Block]].Split(TEXT("-->"), &Start, &End);

			// Blocks are: timestamp, English line(s), ISL gloss. The gloss, always the last line, is what is signed.
			FISLSubtitle& Subtitle = Subtitles.AddDefaulted_GetRef();
			Subtitle.Start = ParseTimestamp(Start);
			Subtitle.End = ParseTimestamp(End);
			Subtitle.Text = Body.Last();
			Subtitle.Text.ParseIntoArrayWS(Subtitle.Words);
		}
		return Subtitles;
	}

	TArray<FString> ToSignNames(TConstArrayView<FString> Words, TFunctionRef<float(const FString&)> GetDuration)
	{
		static const TMap<FString, FString> NumberWords = {
			{ TEXT("zero"), TEXT("0") }, { TEXT("one"), TEXT("1") }, { TEXT("two"), TEXT("2") }, { TEXT("three"), TEXT("3") },
			{ TEXT("four"), TEXT("4") }, { TEXT("five"), TEXT("5") }, { TEXT("six"), TEXT("6") }, { TEXT("seven"), TEXT("7") },
			{ TEXT("eight"), TEXT("8") }, { TEXT("nine"), TEXT("9") }, { TEXT("ten"), TEXT("10") }, { TEXT("hundred"), TEXT("100") },
			{ TEXT("thousand"), TEXT("1000") } };

		TArray<FString> Names;
		for (int32 Index = 0; Index < Words.Num(); ++Index)
		{
			FString Name = ToSignName(Words[Index]);
			// The gloss splits contractions ("i m", "they re"); the sign is one clip (im, theyre).
			if (Words.IsValidIndex(Index + 1))
			{
				static const TSet<FString> ContractionTails = { TEXT("s"), TEXT("m"), TEXT("re"), TEXT("ve"), TEXT("ll"), TEXT("t"), TEXT("d") };
				const FString Next = ToSignName(Words[Index + 1]);
				const FString Joined = Name + Next;
				if (ContractionTails.Contains(Next) && GetDuration(Joined) > 0.f)
				{
					Names.Add(Joined);
					++Index;
					continue;
				}
			}
			if (const FString* Digit = NumberWords.Find(Name); Digit && GetDuration(Name) <= 0.f && GetDuration(*Digit) > 0.f)
			{
				Name = *Digit;
			}
			if (!Name.IsEmpty())
			{
				Names.Add(MoveTemp(Name));
			}
		}
		return Names;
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
			const TArray<FString> Names = ToSignNames(Subtitle.Words, GetDuration);
			const int32 NumWords = Names.Num();
			if (NumWords == 0)
			{
				continue;
			}

			// A block may run on into the gap before the next one.
			const double BlockEnd = Subtitles.IsValidIndex(Index + 1) ? Subtitles[Index + 1].Start : Subtitle.End;
			const double Available = BlockEnd - Subtitle.Start;

			TArray<float> Durations;
			float TotalDuration = 0.f;
			for (const FString& Name : Names)
			{
				const float Duration = GetDuration(Name);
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
