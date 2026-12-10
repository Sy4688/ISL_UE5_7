// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLController.h"

#include "ISL_UE5_7.h"
#include "ISLControlMenuWidget.h"
#include "ISLDemoMenuWidget.h"
#include "ISLMenuContainer.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Components/InputComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "DataDrivenShaderPlatformInfo.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PixelStreamingInputComponent.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
	// Print colors carried over from BP_ISLController.
	const FLinearColor MessageColor(0.f, 0.66f, 1.f);
	const FLinearColor ValueColor(1.f, 0.030249f, 0.100024f);

	// On-screen lines that update in place.
	const FName QueueTextKey(TEXT("ISL.Queue"));
	const FName TestTextKey(TEXT("ISL.Test"));
}

AISLController::AISLController()
{
	PrimaryActorTick.bCanEverTick = true;

	PixelStreamingInput = CreateDefaultSubobject<UPixelStreamingInput>(TEXT("PixelStreamingInput"));

	MontageFolder.Path = TEXT("/Game/Montages");
	SignDurationsFile.FilePath = TEXT("D:/SignSaathi/isl-extension/animation_durations.json");
	TestSubtitleFile.FilePath = TEXT("D:/SignSaathi/isl-extension/subs/video1.srt");

	// ISL gloss order, using only signs whose montages move.
	TestSentences = {
		TEXT("hello i teacher"),              // Hello, I am a teacher.
		TEXT("we learn english grammar"),     // We are learning English grammar.
		TEXT("i want learn pronoun"),         // I want to learn pronouns.
		TEXT("listen teacher repeat"),        // Listen to the teacher and repeat.
		TEXT("remember this lesson thank"),   // Remember this lesson. Thank you.
	};

	SignKeys.Add(EKeys::One, TEXT("1"));
	SignKeys.Add(EKeys::Two, TEXT("2"));
	SignKeys.Add(EKeys::Three, TEXT("3"));
	SignKeys.Add(EKeys::Four, TEXT("4"));

	AvatarKeys.Add(EKeys::M, TEXT("Kioko"));
	AvatarKeys.Add(EKeys::N, TEXT("Vivian"));
}

void AISLController::BeginPlay()
{
	Super::BeginPlay();

	PixelStreamingInput->OnInputEvent.AddDynamic(this, &AISLController::OnMessageReceived);

	APlayerController* PlayerController = UGameplayStatics::GetPlayerController(this, 0);
	if (!PlayerController)
	{
		return;
	}

	EnableInput(PlayerController);
	for (const TPair<FKey, FString>& Binding : SignKeys)
	{
		InputComponent->BindKey(Binding.Key, IE_Pressed, this, &AISLController::HandleSignKey);
	}
	for (const TPair<FKey, FName>& Binding : AvatarKeys)
	{
		InputComponent->BindKey(Binding.Key, IE_Pressed, this, &AISLController::HandleAvatarKey);
	}

	if (bSetupMenuOnBeginPlay)
	{
		SetupMenu(PlayerController);
	}
	if (DemoMenuClass && (!GetWorld()->IsPlayInEditor() || bShowDemoMenuInEditor))
	{
		ShowDemoMenu(PlayerController);
	}
	UpdateFillLight();
}

#if WITH_EDITOR
void AISLController::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);

	// Timings depend on the settings and the montages, so recompute them after either changes.
	SignTimingCache.Reset();
}
#endif

void AISLController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UpdateSubtitleTest();
	UpdateSignQueue();
	UpdateDebugText();
}

bool AISLController::QueueSign(const FString& SignName, float PlayRate)
{
	// Analyzing the montage here, rather than when it starts, keeps the hand-over from stalling a frame.
	UAnimMontage* Montage = FindSignMontage(SignName);
	const bool bFound = Montage && GetSignTiming(Montage).bHasMotion;
	if (!bFound)
	{
		const TCHAR* Reason = Montage ? TEXT("its montage never moves (failed retarget?)") : TEXT("it has no montage");
		Montage = (SignName.IsEmpty() || !GetSignTiming(DefaultMontage).bHasMotion) ? nullptr : DefaultMontage.Get();
		UE_LOG(LogISL, Log, TEXT("%s: cannot sign '%s', %s; %s."), *GetName(), *SignName, Reason,
			Montage ? *FString::Printf(TEXT("playing %s instead"), *Montage->GetName()) : TEXT("skipping it"));
		PrintDebug(FString::Printf(TEXT("Cannot sign '%s': %s"), *SignName, Reason), MessageColor, 2.f);
	}
	if (!Montage)
	{
		return false;
	}

	FISLQueuedSign& Sign = SignQueue.AddDefaulted_GetRef();
	Sign.SignName = SignName;
	Sign.Montage = Montage;
	// A missing or non-positive play rate would freeze the montage, so play those at normal speed.
	Sign.PlayRate = PlayRate > 0.f ? PlayRate : 1.f;
	Sign.QueuedTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;

	if (MaxQueuedSigns > 0 && SignQueue.Num() > MaxQueuedSigns)
	{
		const int32 NumToDrop = SignQueue.Num() - MaxQueuedSigns;
		for (int32 Index = 0; Index < NumToDrop; ++Index)
		{
			UE_LOG(LogISL, Log, TEXT("%s: queue full, dropping '%s'."), *GetName(), *SignQueue[Index].SignName);
		}
		SignQueue.RemoveAt(0, NumToDrop);
		NumDropped += NumToDrop;
	}
	return bFound;
}

bool AISLController::PlaySign(const FString& SignName, float PlayRate)
{
	SignQueue.Reset();
	const bool bFound = QueueSign(SignName, PlayRate);
	if (UAnimInstance* AnimInstance = GetAvatarAnimInstance(); AnimInstance && !SignQueue.IsEmpty())
	{
		StartNextSign(*AnimInstance);
	}
	return bFound;
}

void AISLController::StopSigning()
{
	SignQueue.Reset();
}

FString AISLController::GetCurrentSignName() const
{
	return IsSigning() ? CurrentSign.SignName : FString();
}

UAnimMontage* AISLController::FindSignMontage(const FString& SignName) const
{
	const TObjectPtr<UAnimMontage>* Montage = MontageMap.Find(SignName);
	return Montage ? Montage->Get() : nullptr;
}

namespace
{
	/**
	 * Marks of the trainer's sign clips from Content/SignData/sign_index.json (written by isl_signs.analyse_all), by
	 * clip package path. c0..c1 is the sign itself with the trainer's 1-3 s hold trimmed, so a sign that is
	 * followed by another hands over at the end of the sign, not after the hold.
	 */
	const TMap<FString, FISLSignTiming>& GetSignIndexMarks()
	{
		static TMap<FString, FISLSignTiming> Marks;
		static bool bLoaded = false;
		if (bLoaded)
		{
			return Marks;
		}
		bLoaded = true;
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("SignData/sign_index.json"))))
		{
			return Marks;
		}
		TSharedPtr<FJsonObject> Root;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
		{
			return Marks;
		}
		for (const TPair<FString, TSharedPtr<FJsonValue>>& Sign : Root->Values)
		{
			const TSharedPtr<FJsonObject> Entry = Sign.Value->AsObject();
			const TSharedPtr<FJsonObject>* Clips = nullptr;
			if (!Entry.IsValid() || !Entry->TryGetObjectField(TEXT("clips"), Clips))
			{
				continue;
			}
			for (const TPair<FString, TSharedPtr<FJsonValue>>& Clip : (*Clips)->Values)
			{
				const TSharedPtr<FJsonObject> M = Clip.Value->AsObject();
				FString Path;
				if (!M.IsValid() || !M->TryGetStringField(TEXT("path"), Path))
				{
					continue;
				}
				FISLSignTiming Timing;
				Timing.bHasMotion = true;
				Timing.Length = M->GetNumberField(TEXT("length"));
				Timing.MotionStart = M->GetNumberField(TEXT("m0"));
				Timing.SignStart = M->GetNumberField(TEXT("c0"));
				Timing.SignEnd = M->GetNumberField(TEXT("c1"));
				Timing.MotionEnd = M->GetNumberField(TEXT("m1"));
				Marks.Add(Path, Timing);
			}
		}
		UE_LOG(LogISL, Log, TEXT("Sign marks for %d clips from sign_index.json."), Marks.Num());
		return Marks;
	}
}

FISLSignTiming AISLController::GetSignTiming(UAnimMontage* Montage)
{
	if (!Montage)
	{
		return FISLSignTiming();
	}
	if (const FISLSignTiming* Cached = SignTimingCache.Find(Montage))
	{
		return *Cached;
	}
	// The trainer clips' marks, when the montage plays one of them; otherwise measure the montage.
	if (Montage->SlotAnimTracks.Num() > 0 && Montage->SlotAnimTracks[0].AnimTrack.AnimSegments.Num() > 0)
	{
		if (const UAnimSequenceBase* Clip = Montage->SlotAnimTracks[0].AnimTrack.AnimSegments[0].GetAnimReference())
		{
			if (const FISLSignTiming* Marks = GetSignIndexMarks().Find(Clip->GetPackage()->GetName()))
			{
				return SignTimingCache.Add(Montage, *Marks);
			}
		}
	}
	return SignTimingCache.Add(Montage, ISLSignTiming::Analyze(*Montage, TimingSettings));
}

float AISLController::GetSignDuration(const FString& SignName)
{
	UAnimMontage* Montage = FindSignMontage(SignName);
	const FISLSignTiming Timing = GetSignTiming(Montage);
	if (!Timing.bHasMotion)
	{
		return 0.f;
	}
	const float MontageSeconds = bTrimSigns ? Timing.GetSignDuration() : Timing.MotionEnd - Timing.MotionStart;
	return MontageSeconds / FMath::Max(FMath::Abs(Montage->RateScale), UE_KINDA_SMALL_NUMBER);
}

AActor* AISLController::SwitchAvatar(FName AvatarName)
{
	const TSoftClassPtr<AActor>* AvatarClassRef = AvatarClasses.Find(AvatarName);
	UClass* AvatarClass = AvatarClassRef ? AvatarClassRef->LoadSynchronous() : nullptr;
	if (!AvatarClass)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: no avatar class registered as '%s', or this build does not include it."), *GetName(), *AvatarName.ToString());
		return nullptr;
	}

	// With no avatar to replace, spawn where this controller stands.
	const FTransform SpawnTransform = Avatar ? Avatar->GetActorTransform() : GetActorTransform();

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* NewAvatar = GetWorld()->SpawnActor<AActor>(AvatarClass, SpawnTransform, SpawnParams);
	if (!NewAvatar)
	{
		return nullptr;
	}

	USkeletalMeshComponent* Mesh = NewAvatar->FindComponentByClass<USkeletalMeshComponent>();
	if (Mesh && AvatarAnimClass)
	{
		Mesh->SetAnimInstanceClass(AvatarAnimClass);
	}

	AActor* OldAvatar = Avatar;
	Avatar = NewAvatar;
	CurrentSign = FISLQueuedSign();
	if (OldAvatar)
	{
		OldAvatar->Destroy();
	}
	return NewAvatar;
}

USkeletalMeshComponent* AISLController::GetAvatarMesh() const
{
	return Avatar ? Avatar->FindComponentByClass<USkeletalMeshComponent>() : nullptr;
}

void AISLController::OnMessageReceived(const FString& Descriptor)
{
	// The descriptor arrives with its quotes escaped; drop the backslashes so it parses as JSON.
	const FString Json = Descriptor.Replace(TEXT("\\"), TEXT(""));
	UE_LOG(LogISL, Log, TEXT("%s: Pixel Streaming message %s"), *GetName(), *Json);

	TSharedPtr<FJsonObject> Message;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Message) || !Message.IsValid())
	{
		UE_LOG(LogISL, Warning, TEXT("%s: Pixel Streaming message is not a JSON object: %s"), *GetName(), *Json);
		PrintDebug(TEXT("Unreadable message: ") + Json, ValueColor, 5.f);
		return;
	}

	FString Action;
	if (Message->TryGetStringField(TEXT("action"), Action) && Action.Equals(TEXT("stop"), ESearchCase::IgnoreCase))
	{
		StopSigning();
		return;
	}

	FString Animation;
	double Speed = 0.0;
	Message->TryGetStringField(TEXT("animation"), Animation);
	Message->TryGetNumberField(TEXT("speed"), Speed);
	QueueSign(Animation, static_cast<float>(Speed));
}

void AISLController::RebuildMontageMap()
{
#if WITH_EDITOR
	FARFilter Filter;
	Filter.PackagePaths.Add(FName(*MontageFolder.Path));
	Filter.ClassPaths.Add(UAnimMontage::StaticClass()->GetClassPathName());
	Filter.bRecursivePaths = true;
	Filter.bRecursiveClasses = true;

	TArray<FAssetData> Assets;
	IAssetRegistry::GetChecked().GetAssets(Filter, Assets);

	Modify();
	MontageMap.Reset();
	SignTimingCache.Reset();
	for (const FAssetData& Asset : Assets)
	{
		FString SignName = Asset.AssetName.ToString();
		SignName.RemoveFromStart(MontagePrefix);
		MontageMap.Add(SignName, Cast<UAnimMontage>(Asset.GetAsset()));
	}
	MontageMap.KeySort(TLess<FString>());

	UE_LOG(LogISL, Log, TEXT("%s: MontageMap rebuilt with %d montages from %s."), *GetName(), MontageMap.Num(), *MontageFolder.Path);
#endif
}

void AISLController::ExportSignDurations()
{
	TArray<FString> SignNames;
	MontageMap.GetKeys(SignNames);
	SignNames.Sort();

	// Signs whose montage never moves are left out, so the extension times them as unknown words.
	int32 NumWritten = 0;
	FString Output;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
	Writer->WriteObjectStart();
	for (const FString& SignName : SignNames)
	{
		const float Duration = GetSignDuration(SignName);
		if (Duration > 0.f)
		{
			Writer->WriteRawJSONValue(SignName, FString::Printf(TEXT("%.3f"), Duration));
			++NumWritten;
		}
	}
	Writer->WriteObjectEnd();
	Writer->Close();

	if (FFileHelper::SaveStringToFile(Output, *SignDurationsFile.FilePath))
	{
		UE_LOG(LogISL, Log, TEXT("%s: wrote %d of %d sign durations to %s."), *GetName(), NumWritten, SignNames.Num(), *SignDurationsFile.FilePath);
	}
	else
	{
		UE_LOG(LogISL, Error, TEXT("%s: could not write %s."), *GetName(), *SignDurationsFile.FilePath);
	}
}

bool AISLController::PlaySubtitleFile(const FString& FilePath, float StartSeconds)
{
	const FString Path = FilePath.IsEmpty() ? TestSubtitleFile.FilePath : FilePath;
	FString Content;
	if (!FFileHelper::LoadFileToString(Content, *Path))
	{
		UE_LOG(LogISL, Warning, TEXT("%s: cannot read subtitle file %s."), *GetName(), *Path);
		return false;
	}

	return StartSubtitleTest(ISLSubtitles::ParseSrt(Content), StartSeconds, Path);
}

void AISLController::PlayTestSentences(float Speed)
{
	Speed = FMath::Clamp(Speed, ISLSubtitles::MinSpeed, ISLSubtitles::MaxSpeed);

	// Each sentence becomes a subtitle block just long enough for the extension's speed calculation to pick
	// Speed, followed by a block with no words, so the avatar rests between sentences.
	TArray<FISLSubtitle> Subtitles;
	double Time = 0.0;
	for (const FString& Sentence : TestSentences)
	{
		FISLSubtitle Subtitle;
		Subtitle.Text = Sentence;
		Sentence.ParseIntoArrayWS(Subtitle.Words);
		if (Subtitle.Words.IsEmpty())
		{
			continue;
		}

		float TotalDuration = 0.f;
		for (const FString& Word : Subtitle.Words)
		{
			const float Duration = GetSignDuration(ISLSubtitles::ToSignName(Word));
			if (Duration <= 0.f)
			{
				UE_LOG(LogISL, Warning, TEXT("%s: test sentence word '%s' has no montage that moves."), *GetName(), *Word);
			}
			TotalDuration += Duration > 0.f ? Duration : 1.f;
		}
		const float SignedDuration = FMath::Max(TotalDuration - (Subtitle.Words.Num() - 1) * ISLSubtitles::BlendTime, 0.1f) / Speed;

		Subtitle.Start = Time;
		Subtitle.End = Time + SignedDuration;
		Time = Subtitle.End + TestSentencePause;
		Subtitles.Add(Subtitle);

		FISLSubtitle& Pause = Subtitles.AddDefaulted_GetRef();
		Pause.Start = Subtitle.End;
		Pause.End = Time;
	}
	StartSubtitleTest(MoveTemp(Subtitles), 0.f, TEXT("the test sentences"));
}

bool AISLController::StartSubtitleTest(TArray<FISLSubtitle>&& Subtitles, float StartSeconds, const FString& Source)
{
	TestSubtitles = MoveTemp(Subtitles);
	TestSchedule = ISLSubtitles::Schedule(TestSubtitles, [this](const FString& SignName) { return GetSignDuration(SignName); });
	if (TestSchedule.IsEmpty())
	{
		UE_LOG(LogISL, Warning, TEXT("%s: %s has no subtitles to sign."), *GetName(), *Source);
		return false;
	}

	int32 NumUnknown = 0;
	for (const FISLScheduledSign& Sign : TestSchedule)
	{
		NumUnknown += GetSignDuration(Sign.SignName) > 0.f ? 0 : 1;
	}
	UE_LOG(LogISL, Log, TEXT("%s: playing %s from %.1f s: %d subtitles, %d signs (%d without a montage that moves)."),
		*GetName(), *Source, StartSeconds, TestSubtitles.Num(), TestSchedule.Num(), NumUnknown);

	StopSigning();
	ResetWaitStats();
	TestNextSign = TestSchedule.IndexOfByPredicate([StartSeconds](const FISLScheduledSign& Sign) { return Sign.SendTime >= StartSeconds; });
	TestStartWorldTime = GetWorld()->GetTimeSeconds();
	TestStartSeconds = StartSeconds;
	bTestRunning = TestNextSign != INDEX_NONE;
	return bTestRunning;
}

void AISLController::StopSubtitleFile()
{
	bTestRunning = false;
	StopSigning();
}

FString AISLController::GetTestSubtitleText() const
{
	if (!bTestRunning)
	{
		return FString();
	}
	const double VideoTime = GetTestVideoTime();
	const int32 Shown = TestSubtitles.FindLastByPredicate([VideoTime](const FISLSubtitle& Subtitle) { return Subtitle.Start <= VideoTime; });
	return Shown != INDEX_NONE && VideoTime < TestSubtitles[Shown].End ? TestSubtitles[Shown].Text : FString();
}

void AISLController::LogSignTiming(const FString& SignName)
{
	UAnimMontage* Montage = FindSignMontage(SignName);
	if (!Montage)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: no montage for sign '%s'."), *GetName(), *SignName);
		return;
	}

	TArray<FISLHandSample> Samples;
	ISLSignTiming::SampleHands(*Montage, TimingSettings, Samples);
	const FISLSignTiming Timing = ISLSignTiming::ComputeTiming(Samples, Montage->GetPlayLength(), TimingSettings);

	UE_LOG(LogISL, Log, TEXT("%s (%s): length %.2f, %s, motion %.2f-%.2f, sign %.2f-%.2f (%.2f s)"),
		*SignName, *Montage->GetName(), Timing.Length, Timing.bHasMotion ? TEXT("moves") : TEXT("NO MOTION, T-pose only"),
		Timing.MotionStart, Timing.MotionEnd, Timing.SignStart, Timing.SignEnd, Timing.GetSignDuration());
	if (Samples.Num() < 2)
	{
		return;
	}
	for (const FISLHandSample& Sample : Samples)
	{
		FString Line = FString::Printf(TEXT("  %5.2f%s"), Sample.Time, ISLSignTiming::IsTPose(Sample, TimingSettings) ? TEXT(" T") : TEXT("  "));
		for (int32 Hand = 0; Hand < Sample.Positions.Num(); ++Hand)
		{
			const FVector& Position = Sample.Positions[Hand];
			Line += FString::Printf(TEXT(" | %s (%6.1f %6.1f %6.1f) rest dist %5.1f / %5.1f"),
				*TimingSettings.HandBones[Hand].ToString(), Position.X, Position.Y, Position.Z,
				FVector::Dist(Position, Samples[0].Positions[Hand]), FVector::Dist(Position, Samples.Last().Positions[Hand]));
		}
		UE_LOG(LogISL, Log, TEXT("%s"), *Line);
	}
}

UAnimInstance* AISLController::GetAvatarAnimInstance() const
{
	USkeletalMeshComponent* Mesh = GetAvatarMesh();
	return Mesh ? Mesh->GetAnimInstance() : nullptr;
}

FAnimMontageInstance* AISLController::GetCurrentSignInstance(UAnimInstance& AnimInstance) const
{
	if (!CurrentSign.Montage)
	{
		return nullptr;
	}
	FAnimMontageInstance* Instance = AnimInstance.GetActiveInstanceForMontage(CurrentSign.Montage);
	return Instance && Instance->IsActive() ? Instance : nullptr;
}

bool AISLController::IsSigning() const
{
	UAnimInstance* AnimInstance = GetAvatarAnimInstance();
	const FAnimMontageInstance* Instance = AnimInstance ? GetCurrentSignInstance(*AnimInstance) : nullptr;
	return Instance && Instance->GetPosition() < CurrentSignEnd;
}

void AISLController::UpdateSignQueue()
{
	if (SignQueue.IsEmpty())
	{
		return;
	}
	UAnimInstance* AnimInstance = GetAvatarAnimInstance();
	if (!AnimInstance)
	{
		return;
	}

	if (const FAnimMontageInstance* Instance = GetCurrentSignInstance(*AnimInstance))
	{
		const float Rate = FMath::Abs(Instance->GetPlayRate() * CurrentSign.Montage->RateScale);
		const float TimeLeft = (CurrentSignEnd - Instance->GetPosition()) / FMath::Max(Rate, UE_KINDA_SMALL_NUMBER);
		if (TimeLeft > BlendTime)
		{
			return;
		}
	}
	StartNextSign(*AnimInstance);
}

void AISLController::StartNextSign(UAnimInstance& AnimInstance)
{
	const FISLQueuedSign Sign = SignQueue[0];
	SignQueue.RemoveAt(0);

	const FISLSignTiming Timing = GetSignTiming(Sign.Montage);

	// Mid-sign (hands up), the next sign skips its lift from rest; from rest, it plays the lift.
	bool bFromRest = true;
	if (const FAnimMontageInstance* Instance = GetCurrentSignInstance(AnimInstance))
	{
		bFromRest = Instance->GetPosition() >= GetSignTiming(CurrentSign.Montage).MotionEnd;
	}
	const float StartPosition = (bTrimSigns && !bFromRest) ? Timing.SignStart : Timing.MotionStart;

	const float PlayRate = FMath::Min(Sign.PlayRate * (1.f + CatchUpPerQueuedSign * SignQueue.Num()), FMath::Max(Sign.PlayRate, MaxPlayRate));

	FMontageBlendSettings BlendSettings(bFromRest ? RestBlendTime : BlendTime);
	BlendSettings.BlendMode = BlendMode;
	if (BlendMode == EMontageBlendMode::Standard)
	{
		// Ease the cross-fade in and out; inertialization uses its own decay curve.
		BlendSettings.Blend.BlendOption = EAlphaBlendOption::HermiteCubic;
	}

	// Stopping the other montages in the group makes them blend out instead of piling up in the slot.
	if (AnimInstance.Montage_PlayWithBlendSettings(Sign.Montage, BlendSettings, PlayRate, EMontagePlayReturnType::MontageLength, StartPosition, true) <= 0.f)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: could not play %s on %s."), *GetName(), *Sign.Montage->GetName(), *GetNameSafe(Avatar));
		CurrentSign = FISLQueuedSign();
		return;
	}

	// With nothing queued after it, the sign plays out to its last frame (hands at rest) and holds it,
	// instead of blending to the skeleton's reference pose.
	if (FAnimMontageInstance* Instance = AnimInstance.GetActiveInstanceForMontage(Sign.Montage))
	{
		Instance->bEnableAutoBlendOut = false;
	}

	CurrentSign = Sign;
	CurrentSign.PlayRate = PlayRate;
	CurrentSignEnd = bTrimSigns ? Timing.SignEnd : Timing.MotionEnd;

	const double Wait = GetWorld()->GetTimeSeconds() - Sign.QueuedTime;
	++NumWaits;
	TotalWait += Wait;
	MaxWait = FMath::Max(MaxWait, Wait);

	UE_LOG(LogISL, Log, TEXT("%s: sign '%s' %.2f-%.2f s of %s at x%.2f%s, waited %.2f s, %d queued"),
		*GetName(), *Sign.SignName, StartPosition, CurrentSignEnd, *Sign.Montage->GetName(), PlayRate,
		bFromRest ? TEXT(" from rest") : TEXT(""), Wait, SignQueue.Num());
}

void AISLController::UpdateSubtitleTest()
{
	if (!bTestRunning)
	{
		return;
	}

	const double VideoTime = GetTestVideoTime();
	while (TestSchedule.IsValidIndex(TestNextSign) && TestSchedule[TestNextSign].SendTime <= VideoTime)
	{
		// The same message the extension sends, through the same handler as Pixel Streaming input.
		const FISLScheduledSign& Sign = TestSchedule[TestNextSign++];
		OnMessageReceived(FString::Printf(TEXT("{\"animation\":\"%s\",\"speed\":%s}"), *Sign.SignName, *FString::SanitizeFloat(Sign.Speed)));
	}

	const double VideoEnd = TestSubtitles.Last().End;
	if (!TestSchedule.IsValidIndex(TestNextSign) && SignQueue.IsEmpty() && VideoTime >= VideoEnd)
	{
		bTestRunning = false;
		const FString Summary = FString::Printf(TEXT("Subtitle test finished. %s"), *DescribeWaitStats());
		UE_LOG(LogISL, Log, TEXT("%s: %s"), *GetName(), *Summary);
		PrintDebug(Summary, ValueColor, 30.f);
		return;
	}

	if (bPrintDebugMessages)
	{
		UKismetSystemLibrary::PrintString(this, FString::Printf(TEXT("Video %.1f / %.1f s   %s"), VideoTime, VideoEnd, *GetTestSubtitleText()),
			true, false, ValueColor, 0.5f, TestTextKey);
	}
}

double AISLController::GetTestVideoTime() const
{
	return GetWorld()->GetTimeSeconds() - TestStartWorldTime + TestStartSeconds;
}

void AISLController::UpdateDebugText() const
{
	if (!bPrintDebugMessages)
	{
		return;
	}
	const bool bSigning = IsSigning();
	if (!bSigning && SignQueue.IsEmpty())
	{
		return;
	}

	FString Text = bSigning
		? FString::Printf(TEXT("Sign: %s x%.2f"), *CurrentSign.SignName, CurrentSign.PlayRate)
		: FString(TEXT("Sign: -"));
	if (!SignQueue.IsEmpty())
	{
		TArray<FString> Upcoming;
		for (int32 Index = 0; Index < FMath::Min(SignQueue.Num(), 5); ++Index)
		{
			Upcoming.Add(SignQueue[Index].SignName);
		}
		Text += FString::Printf(TEXT("   Queued %d: %s%s"), SignQueue.Num(), *FString::Join(Upcoming, TEXT(" ")), SignQueue.Num() > 5 ? TEXT(" ...") : TEXT(""));
	}
	Text += TEXT("   ") + DescribeWaitStats();
	UKismetSystemLibrary::PrintString(this, Text, true, false, MessageColor, 0.5f, QueueTextKey);
}

void AISLController::ResetWaitStats()
{
	NumWaits = 0;
	TotalWait = 0.0;
	MaxWait = 0.0;
	NumDropped = 0;
}

FString AISLController::DescribeWaitStats() const
{
	FString Text = FString::Printf(TEXT("Queue wait: avg %.2f s, max %.2f s over %d signs"), NumWaits ? TotalWait / NumWaits : 0.0, MaxWait, NumWaits);
	if (NumDropped > 0)
	{
		Text += FString::Printf(TEXT(", %d dropped"), NumDropped);
	}
	return Text;
}

void AISLController::SetupMenu(APlayerController* PlayerController)
{
	UISLControlMenuWidget* Menu = MenuContainer ? MenuContainer->GetControlMenu() : nullptr;
	if (!Menu)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: bSetupMenuOnBeginPlay is set but MenuContainer has no control menu."), *GetName());
		return;
	}

	Menu->OnSignRequested.AddDynamic(this, &AISLController::HandleMenuSignRequested);
	Menu->OnAvatarRequested.AddDynamic(this, &AISLController::HandleMenuAvatarRequested);

	PlayerController->SetShowMouseCursor(true);
	UWidgetBlueprintLibrary::SetInputMode_GameAndUIEx(PlayerController, Menu, EMouseLockMode::DoNotLock, true, false);
}

void AISLController::ShowDemoMenu(APlayerController* PlayerController)
{
	DemoMenu = CreateWidget<UISLDemoMenuWidget>(PlayerController, DemoMenuClass);
	if (!DemoMenu)
	{
		return;
	}
	DemoMenu->Controller = this;
	DemoMenu->AddToViewport();

	// The first time the app runs on a PC, benchmark its CPU and GPU and pick the graphics quality to match
	// (Low on integrated graphics). The choice is saved, and the menu's Quality button changes it.
	UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (Settings && Settings->GetLastGPUBenchmarkResult() < 0.f)
	{
		Settings->RunHardwareBenchmark();
		Settings->ApplyHardwareBenchmarkResults();
		UE_LOG(LogISL, Log, TEXT("%s: first run, benchmark CPU %.0f GPU %.0f, quality level %d."), *GetName(),
			Settings->GetLastCPUBenchmarkResult(), Settings->GetLastGPUBenchmarkResult(), Settings->GetOverallScalabilityLevel());
	}

	// The level's default pawn flies and turns with the keys and mouse; keep it framing the avatar.
	PlayerController->SetIgnoreMoveInput(true);
	PlayerController->SetIgnoreLookInput(true);
	PlayerController->SetShowMouseCursor(true);
	// Leave keyboard focus on the game so the debug keys still work.
	UWidgetBlueprintLibrary::SetInputMode_GameAndUIEx(PlayerController, nullptr, EMouseLockMode::DoNotLock, false, false);

	InputComponent->BindKey(EKeys::Escape, IE_Pressed, this, &AISLController::HandleQuitKey);
}

void AISLController::HandleQuitKey()
{
	UKismetSystemLibrary::QuitGame(this, UGameplayStatics::GetPlayerController(this, 0), EQuitPreference::Quit, false);
}

int32 AISLController::GetQualityLevel() const
{
	const UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	return Settings ? Settings->GetOverallScalabilityLevel() : -1;
}

void AISLController::SetQualityLevel(int32 Level)
{
	if (UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		Settings->SetOverallScalabilityLevel(FMath::Clamp(Level, 0, 3));
		// Not ApplySettings, which would also re-apply the saved window mode and resolution.
		Settings->ApplyNonResolutionSettings();
		Settings->SaveSettings();
	}
	UpdateFillLight();
}

void AISLController::UpdateFillLight()
{
	static const IConsoleVariable* GIMethod = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DynamicGlobalIlluminationMethod"));
	static const IConsoleVariable* LumenAllowed = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.DiffuseIndirect.Allow"));
	const bool bLumen = GIMethod && GIMethod->GetInt() == 1 && LumenAllowed && LumenAllowed->GetInt() != 0
		&& FDataDrivenShaderPlatformInfo::GetSupportsLumenGI(GMaxRHIShaderPlatform);
	const bool bShowFill = !bLumen && FillLightIntensity > 0.f;

	if (bShowFill && !FillLight)
	{
		// Lumen's light on the face is bounced off the white studio around it, so capture the whole studio
		// (a 1 cm sky distance makes every surface count as sky), floor included, from where the camera stands.
		const APawn* Viewer = UGameplayStatics::GetPlayerPawn(this, 0);
		const FTransform CaptureTransform(Viewer ? Viewer->GetActorLocation() : GetActorLocation());
		FillLight = GetWorld()->SpawnActorDeferred<ASkyLight>(ASkyLight::StaticClass(), CaptureTransform);
		USkyLightComponent* Light = FillLight->GetLightComponent();
		Light->SetMobility(EComponentMobility::Movable);
		Light->SourceType = SLS_CapturedScene;
		Light->SkyDistanceThreshold = 1.f;
		Light->bLowerHemisphereIsBlack = false;
		Light->Intensity = FillLightIntensity;
		FillLight->FinishSpawning(CaptureTransform);
		Light->RecaptureSky();
	}
	if (FillLight)
	{
		FillLight->GetLightComponent()->SetVisibility(bShowFill);
	}
}

void AISLController::HandleSignKey(FKey Key)
{
	if (const FString* SignName = SignKeys.Find(Key))
	{
		QueueSign(*SignName);
	}
}

void AISLController::HandleAvatarKey(FKey Key)
{
	if (const FName* AvatarName = AvatarKeys.Find(Key))
	{
		SwitchAvatar(*AvatarName);
	}
}

void AISLController::HandleMenuSignRequested(const FString& SignName)
{
	QueueSign(SignName);
}

void AISLController::HandleMenuAvatarRequested(FName AvatarName)
{
	SwitchAvatar(AvatarName);
}

void AISLController::PrintDebug(const FString& Message, const FLinearColor& Color, float Duration) const
{
	if (bPrintDebugMessages)
	{
		UKismetSystemLibrary::PrintString(this, Message, true, true, Color, Duration);
	}
}
