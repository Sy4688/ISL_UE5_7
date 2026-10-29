// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimMontage.h"
#include "Engine/EngineTypes.h"
#include "GameFramework/Actor.h"
#include "InputCoreTypes.h"
#include "ISLSignTiming.h"
#include "ISLSubtitles.h"
#include "ISLController.generated.h"

class AISLMenuContainer;
class APlayerController;
class ASkyLight;
class UISLDemoMenuWidget;
class UAnimInstance;
class UPixelStreamingInput;
class USkeletalMeshComponent;
struct FAnimMontageInstance;

/** A sign waiting in AISLController's queue. */
USTRUCT()
struct FISLQueuedSign
{
	GENERATED_BODY()

	UPROPERTY()
	FString SignName;

	UPROPERTY()
	TObjectPtr<UAnimMontage> Montage;

	UPROPERTY()
	float PlayRate = 1.f;

	/** World time the sign was queued, for the wait statistics. */
	UPROPERTY()
	double QueuedTime = 0.0;
};

/**
 * Plays sign-language montages on the current MetaHuman avatar.
 * Native base of BP_ISLController; also holds the logic that used to live in the Main level Blueprint.
 *
 * - Pixel Streaming UI messages such as {"animation": "hello", "speed": 1.0} queue the montage mapped to "hello";
 *   {"action": "stop"} empties the queue.
 * - Queued signs play back to back. Each one is cut to its signing part (FISLSignTiming) and blends into the next,
 *   so the hands do not drop to rest between words. When the queue runs dry the last sign finishes and holds its rest pose.
 * - Debug keys queue signs (SignKeys) or swap the avatar (AvatarKeys).
 * - ISL.* console commands (see ISLConsoleCommands.cpp) and PlaySubtitleFile test it all without the Chrome extension.
 * - Optionally binds the in-world control menu (MenuContainer) on BeginPlay.
 * - In a packaged game, shows the demo app's on-screen menu (DemoMenuClass).
 */
UCLASS()
class ISL_UE5_7_API AISLController : public AActor
{
	GENERATED_BODY()

public:
	AISLController();

	virtual void Tick(float DeltaSeconds) override;

	/**
	 * Adds SignName to the end of the queue, to play at PlayRate.
	 * A sign with no montage, or whose montage never moves, is replaced by DefaultMontage, or skipped if there is none.
	 * @return True if SignName has a montage that moves.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	bool QueueSign(const FString& SignName, float PlayRate = 1.f);

	/** Empties the queue and plays SignName right away, blending out of the sign in progress. */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	bool PlaySign(const FString& SignName, float PlayRate = 1.f);

	/** Empties the queue. The sign in progress finishes and the hands return to rest. */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	void StopSigning();

	UFUNCTION(BlueprintPure, Category = "ISL")
	int32 GetQueuedSignCount() const { return SignQueue.Num(); }

	/** The sign being signed now, or empty while the hands are at rest. */
	UFUNCTION(BlueprintPure, Category = "ISL")
	FString GetCurrentSignName() const;

	/** The montage MontageMap holds for SignName (ignoring case), or null. */
	UFUNCTION(BlueprintPure, Category = "ISL")
	UAnimMontage* FindSignMontage(const FString& SignName) const;

	/** Where the signing is inside Montage, found from its wrist movement on first use and cached. */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	FISLSignTiming GetSignTiming(UAnimMontage* Montage);

	/** Forgets the cached sign timings, so they are recomputed with the current TimingSettings. */
	void ClearSignTimingCache() { SignTimingCache.Reset(); }

	/** Seconds SignName takes at speed 1 when it follows another sign; 0 if it has no montage or its montage never moves. */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	float GetSignDuration(const FString& SignName);

	/**
	 * Replaces the avatar with a new actor of the class registered under AvatarName in AvatarClasses,
	 * spawned at the old avatar's transform and given AvatarAnimClass. The old avatar is destroyed.
	 * Fails in a packaged build that does not include that avatar.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	AActor* SwitchAvatar(FName AvatarName);

	UFUNCTION(BlueprintPure, Category = "ISL")
	USkeletalMeshComponent* GetAvatarMesh() const;

	/**
	 * Handles one Pixel Streaming UI interaction, a JSON object:
	 * {"animation": "<sign>", "speed": <play rate>} queues a sign; {"action": "stop"} calls StopSigning.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	void OnMessageReceived(const FString& Descriptor);

	/**
	 * Refills MontageMap with every AnimMontage under MontageFolder, keyed by asset name without MontagePrefix.
	 * Run it from BP_ISLController's Class Defaults, then save the Blueprint.
	 */
	UFUNCTION(CallInEditor, Category = "ISL|Montages")
	void RebuildMontageMap();

	/**
	 * Writes every sign's duration (GetSignDuration) to SignDurationsFile as JSON, for the Chrome extension's
	 * speed calculator. Run it after RebuildMontageMap or after changing the trimming settings.
	 */
	UFUNCTION(CallInEditor, Category = "ISL|Montages")
	void ExportSignDurations();

	/**
	 * Plays a gloss .srt file the way the Chrome extension plays it alongside a YouTube video: the same send times
	 * and speeds (speed-calculator.js), sent through OnMessageReceived on this world's clock. No browser needed.
	 * @param FilePath     The .srt file; empty uses TestSubtitleFile.
	 * @param StartSeconds Video time to start from.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL|Test")
	bool PlaySubtitleFile(const FString& FilePath, float StartSeconds = 0.f);

	/**
	 * Signs TestSentences one after another for a demo, the way PlaySubtitleFile plays a subtitle file: each sentence
	 * is a subtitle block timed so the extension's speed calculation picks Speed, with TestSentencePause between them.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL|Test")
	void PlayTestSentences(float Speed = 1.f);

	/** Stops PlaySubtitleFile or PlayTestSentences and empties the queue. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Test")
	void StopSubtitleFile();

	/** True from PlaySubtitleFile or PlayTestSentences until its last sign has started and its last subtitle has ended. */
	UFUNCTION(BlueprintPure, Category = "ISL|Test")
	bool IsSubtitleTestRunning() const { return bTestRunning; }

	/** The text of the test subtitle showing now; empty between subtitles and when no test runs. */
	UFUNCTION(BlueprintPure, Category = "ISL|Test")
	FString GetTestSubtitleText() const;

	/** Logs SignName's timing and its sampled wrist distances from rest, to check or tune TimingSettings. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Test")
	void LogSignTiming(const FString& SignName);

	/** The overall graphics quality: 0 Low, 1 Medium, 2 High, 3 Epic, or -1 for a mix, as the first-run benchmark may pick. */
	UFUNCTION(BlueprintPure, Category = "ISL|Quality")
	int32 GetQualityLevel() const;

	/** Sets every scalability group to Level (0 Low to 3 Epic) and saves it for the next launch. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Quality")
	void SetQualityLevel(int32 Level);

	/** The MetaHuman currently signing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL")
	TObjectPtr<AActor> Avatar;

	/** Sign name, as sent in the "animation" field, to its montage. Lookups ignore case. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Montages")
	TMap<FString, TObjectPtr<UAnimMontage>> MontageMap;

	/** Played when a requested sign has no montage. Clear it to skip unknown signs instead. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Montages")
	TObjectPtr<UAnimMontage> DefaultMontage;

	/** Folder RebuildMontageMap scans. */
	UPROPERTY(EditDefaultsOnly, Category = "ISL|Montages", meta = (ContentDir))
	FDirectoryPath MontageFolder;

	/** Prefix RebuildMontageMap strips from montage asset names. */
	UPROPERTY(EditDefaultsOnly, Category = "ISL|Montages")
	FString MontagePrefix = TEXT("AM_");

	/** Where ExportSignDurations writes: the Chrome extension's animation_durations.json. */
	UPROPERTY(EditDefaultsOnly, Category = "ISL|Montages", meta = (FilePathFilter = "json"))
	FFilePath SignDurationsFile;

	/**
	 * How one sign hands over to the next. Inertialization keeps the hands moving smoothly and needs an
	 * Inertialization node after the slot in the avatar's Anim Blueprint (ABP_ISL has one); Standard cross-fades.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback")
	EMontageBlendMode BlendMode = EMontageBlendMode::Inertialization;

	/**
	 * Seconds one sign blends into the next. The next sign starts this long before the current one reaches
	 * SignEnd, matching BLEND_TIME in the extension's speed-calculator.js.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback", meta = (ClampMin = "0", Units = "s"))
	float BlendTime = 0.25f;

	/** Seconds to blend into a sign when the hands start from rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback", meta = (ClampMin = "0", Units = "s"))
	float RestBlendTime = 0.4f;

	/**
	 * Play each sign from SignStart to SignEnd, cutting the lift from rest and the drop back to it.
	 * Off plays each sign's whole movement, MotionStart to MotionEnd.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback")
	bool bTrimSigns = true;

	/** How GetSignTiming finds the signing part of a montage. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback")
	FISLSignTimingSettings TimingSettings;

	/**
	 * Each sign still waiting when a sign starts speeds that sign up by this fraction, so a backlog catches up
	 * with the video. 0 plays every sign at the speed it was sent with.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback", meta = (ClampMin = "0"))
	float CatchUpPerQueuedSign = 0.1f;

	/** Catch-up never raises a sign's play rate above this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback", meta = (ClampMin = "0.1"))
	float MaxPlayRate = 3.f;

	/** When more signs than this are waiting, the oldest are dropped to stay close to the video. 0 keeps them all. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Playback", meta = (ClampMin = "0"))
	int32 MaxQueuedSigns = 0;

	/**
	 * Avatars SwitchAvatar can spawn, by name. Soft references, so a packaged build only carries the avatars the level
	 * places: a MetaHuman is several hundred MB.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Avatar")
	TMap<FName, TSoftClassPtr<AActor>> AvatarClasses;

	/** Anim class given to the skeletal mesh of a newly spawned avatar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Avatar")
	TSubclassOf<UAnimInstance> AvatarAnimClass;

	/** Keys that queue a sign. */
	UPROPERTY(EditAnywhere, Category = "ISL|Input")
	TMap<FKey, FString> SignKeys;

	/** Keys that switch the avatar, by AvatarClasses name. */
	UPROPERTY(EditAnywhere, Category = "ISL|Input")
	TMap<FKey, FName> AvatarKeys;

	/** The in-world control menu, used when bSetupMenuOnBeginPlay is set. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "ISL|Menu")
	TObjectPtr<AISLMenuContainer> MenuContainer;

	/**
	 * On BeginPlay, bind MenuContainer's buttons, show the mouse cursor and switch to Game And UI input.
	 * Off by default: this chain was not wired to BeginPlay in the original level Blueprint.
	 */
	UPROPERTY(EditAnywhere, Category = "ISL|Menu")
	bool bSetupMenuOnBeginPlay = false;

	/**
	 * The packaged demo app's on-screen menu (WBP_DemoMenu): Play signs TestSentences, Stop, Exit.
	 * Shown on BeginPlay in a packaged or standalone game, which also fixes the camera and quits on Escape.
	 */
	UPROPERTY(EditAnywhere, Category = "ISL|Menu")
	TSubclassOf<UISLDemoMenuWidget> DemoMenuClass;

	/** Also show DemoMenuClass in Play In Editor. Off, so the Pixel Streaming view stays clear of it. */
	UPROPERTY(EditAnywhere, Category = "ISL|Menu")
	bool bShowDemoMenuInEditor = false;

	/**
	 * Intensity of the sky light that stands in for Lumen's bounce light when Lumen is off (Low global illumination
	 * quality, or a GPU without Lumen support); without it the shadowed side of the avatar's face goes black.
	 * 0 turns it off.
	 */
	UPROPERTY(EditAnywhere, Category = "ISL|Quality", meta = (ClampMin = "0"))
	float FillLightIntensity = 1.f;

	/** The .srt file PlaySubtitleFile and the ISL.Srt console command play when given none. */
	UPROPERTY(EditAnywhere, Category = "ISL|Test", meta = (FilePathFilter = "srt"))
	FFilePath TestSubtitleFile;

	/**
	 * Sentences PlayTestSentences and the ISL.TestAnimations console command sign, as space-separated ISL gloss.
	 * Use words whose montages move: ISL.Signs lists them.
	 */
	UPROPERTY(EditAnywhere, Category = "ISL|Test")
	TArray<FString> TestSentences;

	/** Seconds of rest between test sentences. */
	UPROPERTY(EditAnywhere, Category = "ISL|Test", meta = (ClampMin = "0", Units = "s"))
	float TestSentencePause = 1.5f;

	/** Show the sign queue, wait times and test subtitles on screen (development builds only). */
	UPROPERTY(EditAnywhere, Category = "ISL|Debug")
	bool bPrintDebugMessages = true;

protected:
	virtual void BeginPlay() override;

#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif

	UPROPERTY(VisibleAnywhere, Category = "ISL")
	TObjectPtr<UPixelStreamingInput> PixelStreamingInput;

private:
	UAnimInstance* GetAvatarAnimInstance() const;

	/** The montage instance of CurrentSign, if it is still playing on the avatar. */
	FAnimMontageInstance* GetCurrentSignInstance(UAnimInstance& AnimInstance) const;

	/** True while CurrentSign is before its hand-over point, so not yet dropping to rest. */
	bool IsSigning() const;

	/** Starts the next queued sign once the current one reaches its hand-over point. */
	void UpdateSignQueue();
	void StartNextSign(UAnimInstance& AnimInstance);

	/** Schedules Subtitles as the extension would and starts sending their signs from StartSeconds. */
	bool StartSubtitleTest(TArray<FISLSubtitle>&& Subtitles, float StartSeconds, const FString& Source);
	void UpdateSubtitleTest();
	double GetTestVideoTime() const;
	void UpdateDebugText() const;
	void ResetWaitStats();
	FString DescribeWaitStats() const;

	void SetupMenu(APlayerController* PlayerController);
	void ShowDemoMenu(APlayerController* PlayerController);
	void HandleQuitKey();

	/** Shows FillLight, spawning it the first time, while Lumen is off, and hides it while Lumen is on. */
	void UpdateFillLight();
	void HandleSignKey(FKey Key);
	void HandleAvatarKey(FKey Key);
	void PrintDebug(const FString& Message, const FLinearColor& Color, float Duration) const;

	UFUNCTION()
	void HandleMenuSignRequested(const FString& SignName);

	UFUNCTION()
	void HandleMenuAvatarRequested(FName AvatarName);

	UPROPERTY(Transient)
	TObjectPtr<UISLDemoMenuWidget> DemoMenu;

	UPROPERTY(Transient)
	TObjectPtr<ASkyLight> FillLight;

	UPROPERTY(Transient)
	TArray<FISLQueuedSign> SignQueue;

	/** The sign playing now. Its Montage is null before the first sign and after an avatar switch. */
	UPROPERTY(Transient)
	FISLQueuedSign CurrentSign;

	/** Montage time at which CurrentSign hands over to the next sign. */
	float CurrentSignEnd = 0.f;

	UPROPERTY(Transient)
	TMap<TObjectPtr<UAnimMontage>, FISLSignTiming> SignTimingCache;

	/** Seconds signs waited in the queue before playing: how far the avatar lags behind the messages. */
	int32 NumWaits = 0;
	double TotalWait = 0.0;
	double MaxWait = 0.0;
	int32 NumDropped = 0;

	/** PlaySubtitleFile state. */
	TArray<FISLSubtitle> TestSubtitles;
	TArray<FISLScheduledSign> TestSchedule;
	int32 TestNextSign = 0;
	double TestStartWorldTime = 0.0;
	double TestStartSeconds = 0.0;
	bool bTestRunning = false;
};
