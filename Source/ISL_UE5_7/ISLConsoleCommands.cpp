// Fill out your copyright notice in the Description page of Project Settings.

// ISL.* console commands, for testing signing in Play In Editor without the Chrome extension.
// Open the console with the ` (backtick) key while playing.

#include "ISLController.h"

#include "ISL_UE5_7.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

namespace
{
	/** The ISLController in World, or else in any running game or Play In Editor world. */
	AISLController* FindController(UWorld* World)
	{
		auto FindIn = [](UWorld* InWorld) -> AISLController*
		{
			if (InWorld)
			{
				for (TActorIterator<AISLController> It(InWorld); It; ++It)
				{
					return *It;
				}
			}
			return nullptr;
		};

		if (AISLController* Controller = FindIn(World))
		{
			return Controller;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (Context.WorldType == EWorldType::PIE || Context.WorldType == EWorldType::Game)
			{
				if (AISLController* Controller = FindIn(Context.World()))
				{
					return Controller;
				}
			}
		}
		UE_LOG(LogISL, Warning, TEXT("No ISLController is playing. Start Play In Editor first."));
		return nullptr;
	}

	void RunWithController(UWorld* World, TFunctionRef<void(AISLController&)> Command)
	{
		if (AISLController* Controller = FindController(World))
		{
			Command(*Controller);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs SignCommand(
		TEXT("ISL.Sign"),
		TEXT("Queue signs as one sentence: ISL.Sign i am a teacher. Add :<speed> to a word to set its play rate: ISL.Sign hello:2 teacher"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunWithController(World, [&Args](AISLController& Controller)
			{
				for (const FString& Arg : Args)
				{
					FString Word = Arg;
					FString Speed;
					Arg.Split(TEXT(":"), &Word, &Speed);
					Controller.QueueSign(ISLSubtitles::ToSignName(Word), Speed.IsEmpty() ? 1.f : FCString::Atof(*Speed));
				}
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs MessageCommand(
		TEXT("ISL.Message"),
		TEXT("Handle a raw Pixel Streaming message, as if the extension sent it: ISL.Message {\"animation\":\"hello\",\"speed\":1.5}"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunWithController(World, [&Args](AISLController& Controller)
			{
				Controller.OnMessageReceived(FString::Join(Args, TEXT(" ")));
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs StopCommand(
		TEXT("ISL.Stop"),
		TEXT("Empty the sign queue and stop any subtitle test."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunWithController(World, [](AISLController& Controller)
			{
				Controller.StopSubtitleFile();
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs SrtCommand(
		TEXT("ISL.Srt"),
		TEXT("Sign a gloss .srt file the way the Chrome extension does with its YouTube video: ISL.Srt [file.srt] [start seconds]. ")
		TEXT("Without a file it plays the controller's TestSubtitleFile."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> PathParts = Args;
			float StartSeconds = 0.f;
			if (!PathParts.IsEmpty() && PathParts.Last().IsNumeric())
			{
				StartSeconds = FCString::Atof(*PathParts.Pop());
			}
			RunWithController(World, [&PathParts, StartSeconds](AISLController& Controller)
			{
				Controller.PlaySubtitleFile(FString::Join(PathParts, TEXT(" ")), StartSeconds);
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs TestAnimationsCommand(
		TEXT("ISL.TestAnimations"),
		TEXT("Sign the controller's TestSentences, ready-made sentences whose signs all have working animations, through the same ")
		TEXT("timing, queue and blending as the extension's signs: ISL.TestAnimations [speed 1-3, default 1]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const float Speed = Args.IsEmpty() ? 1.f : FCString::Atof(*Args[0]);
			RunWithController(World, [Speed](AISLController& Controller)
			{
				Controller.PlayTestSentences(Speed);
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs SetCommand(
		TEXT("ISL.Set"),
		TEXT("Change an ISLController setting while playing, in the text form the Details panel copies: ")
		TEXT("ISL.Set BlendTime 0.3, ISL.Set BlendMode Standard, ISL.Set bTrimSigns False, ISL.Set TimingSettings.SigningSpaceFraction 0.5. ")
		TEXT("Without a value it prints the current one. Changes last until Play stops."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (Args.IsEmpty())
			{
				UE_LOG(LogISL, Warning, TEXT("Usage: ISL.Set <Property>[.<Member>] [Value]"));
				return;
			}
			RunWithController(World, [&Args](AISLController& Controller)
			{
				// Walk "Struct.Member" paths down from the controller.
				TArray<FString> Path;
				Args[0].ParseIntoArray(Path, TEXT("."));
				const UStruct* Owner = Controller.GetClass();
				void* Container = &Controller;
				FProperty* Property = nullptr;
				for (int32 Index = 0; Index < Path.Num(); ++Index)
				{
					Property = Owner ? FindFProperty<FProperty>(Owner, *Path[Index]) : nullptr;
					if (!Property)
					{
						UE_LOG(LogISL, Warning, TEXT("ISL.Set: %s has no property %s."), *GetNameSafe(Owner), *Path[Index]);
						return;
					}
					if (Index + 1 < Path.Num())
					{
						const FStructProperty* StructProperty = CastField<FStructProperty>(Property);
						Owner = StructProperty ? StructProperty->Struct : nullptr;
						Container = Property->ContainerPtrToValuePtr<void>(Container);
					}
				}
				void* Value = Property->ContainerPtrToValuePtr<void>(Container);

				if (Args.Num() > 1)
				{
					const FString NewValue = FString::Join(TArrayView<const FString>(Args).RightChop(1), TEXT(" "));
					if (!Property->ImportText_Direct(*NewValue, Value, &Controller, PPF_None))
					{
						UE_LOG(LogISL, Warning, TEXT("ISL.Set: '%s' is not a valid %s."), *NewValue, *Property->GetCPPType());
						return;
					}
					Controller.ClearSignTimingCache();
				}
				FString Current;
				Property->ExportTextItem_Direct(Current, Value, nullptr, &Controller, PPF_None);
				UE_LOG(LogISL, Log, TEXT("%s = %s"), *Args[0], *Current);
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs TimingCommand(
		TEXT("ISL.Timing"),
		TEXT("Log where a sign's signing starts and ends inside its montage, with the sampled wrist movement: ISL.Timing hello"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunWithController(World, [&Args](AISLController& Controller)
			{
				for (const FString& Arg : Args)
				{
					Controller.LogSignTiming(Arg);
				}
			});
		}));

	FAutoConsoleCommandWithWorldAndArgs ListCommand(
		TEXT("ISL.Signs"),
		TEXT("List the signs that have a montage, with their durations, flagging montages that never move: ISL.Signs [prefix]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunWithController(World, [&Args](AISLController& Controller)
			{
				const FString Prefix = Args.IsEmpty() ? FString() : Args[0];
				TArray<FString> SignNames;
				Controller.MontageMap.GetKeys(SignNames);
				SignNames.Sort();
				for (const FString& SignName : SignNames)
				{
					if (SignName.StartsWith(Prefix))
					{
						const FISLSignTiming Timing = Controller.GetSignTiming(Controller.FindSignMontage(SignName));
						UE_LOG(LogISL, Log, TEXT("%-16s %5.2f s (montage %5.2f s)%s"), *SignName, Controller.GetSignDuration(SignName), Timing.Length,
							Timing.bHasMotion ? TEXT("") : TEXT("  NO MOTION: its animation is only the T-pose"));
					}
				}
			});
		}));
}
