// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InputCoreTypes.h"
#include "ISLController.generated.h"

class AISLMenuContainer;
class APlayerController;
class UAnimInstance;
class UAnimMontage;
class UPixelStreamingInput;
class USkeletalMeshComponent;

/**
 * Plays sign-language montages on the current MetaHuman avatar.
 * Native base of BP_ISLController; also holds the logic that used to live in the Main level Blueprint.
 *
 * - Pixel Streaming UI messages such as {"animation": "hello", "speed": 1.0} play the montage mapped to "hello".
 * - Debug keys play signs (SignKeys) or swap the avatar (AvatarKeys).
 * - Optionally binds the in-world control menu (MenuContainer) on BeginPlay.
 */
UCLASS()
class ISL_UE5_7_API AISLController : public AActor
{
	GENERATED_BODY()

public:
	AISLController();

	/**
	 * Plays the montage mapped to SignName on the avatar.
	 * Falls back to DefaultMontage at rate 1 when SignName has no montage.
	 * @return True if SignName was found in MontageMap.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	bool PlaySign(const FString& SignName, float PlayRate = 1.f, bool bStopAllMontages = false);

	/** Plays Montage on the avatar's skeletal mesh. Returns the montage length, or 0 if it did not play. */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	float PlayMontageOnAvatar(UAnimMontage* Montage, float PlayRate = 1.f, bool bStopAllMontages = false);

	/**
	 * Replaces the avatar with a new actor of the class registered under AvatarName in AvatarClasses,
	 * spawned at the old avatar's transform and given AvatarAnimClass. The old avatar is destroyed.
	 */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	AActor* SwitchAvatar(FName AvatarName);

	UFUNCTION(BlueprintPure, Category = "ISL")
	USkeletalMeshComponent* GetAvatarMesh() const;

	/** Handles one Pixel Streaming UI interaction: a JSON object with "animation" and "speed" fields. */
	UFUNCTION(BlueprintCallable, Category = "ISL")
	void OnMessageReceived(const FString& Descriptor);

	/**
	 * Refills MontageMap with every AnimMontage under MontageFolder, keyed by asset name without MontagePrefix.
	 * Run it from BP_ISLController's Class Defaults, then save the Blueprint.
	 */
	UFUNCTION(CallInEditor, Category = "ISL|Montages")
	void RebuildMontageMap();

	/** The MetaHuman currently signing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL")
	TObjectPtr<AActor> Avatar;

	/** Sign name, as sent in the "animation" field, to its montage. Lookups ignore case. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Montages")
	TMap<FString, TObjectPtr<UAnimMontage>> MontageMap;

	/** Played when a requested sign has no montage. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Montages")
	TObjectPtr<UAnimMontage> DefaultMontage;

	/** Folder RebuildMontageMap scans. */
	UPROPERTY(EditDefaultsOnly, Category = "ISL|Montages", meta = (ContentDir))
	FDirectoryPath MontageFolder;

	/** Prefix RebuildMontageMap strips from montage asset names. */
	UPROPERTY(EditDefaultsOnly, Category = "ISL|Montages")
	FString MontagePrefix = TEXT("AM_");

	/** Avatars SwitchAvatar can spawn, by name. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Avatar")
	TMap<FName, TSubclassOf<AActor>> AvatarClasses;

	/** Anim class given to the skeletal mesh of a newly spawned avatar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ISL|Avatar")
	TSubclassOf<UAnimInstance> AvatarAnimClass;

	/** Keys that play a sign, stopping any montage already playing. */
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

	/** Print incoming Pixel Streaming messages on screen and to the log (development builds only). */
	UPROPERTY(EditAnywhere, Category = "ISL|Debug")
	bool bPrintDebugMessages = true;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "ISL")
	TObjectPtr<UPixelStreamingInput> PixelStreamingInput;

private:
	void SetupMenu(APlayerController* PlayerController);
	void HandleSignKey(FKey Key);
	void HandleAvatarKey(FKey Key);
	void PrintDebug(const FString& Message, const FLinearColor& Color, float Duration) const;

	UFUNCTION()
	void HandleMenuSignRequested(const FString& SignName);

	UFUNCTION()
	void HandleMenuAvatarRequested(FName AvatarName);
};
