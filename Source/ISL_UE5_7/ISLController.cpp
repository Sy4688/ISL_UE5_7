// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLController.h"

#include "ISL_UE5_7.h"
#include "ISLControlMenuWidget.h"
#include "ISLMenuContainer.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Components/InputComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "PixelStreamingInputComponent.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	// Print colors carried over from BP_ISLController.
	const FLinearColor MessageColor(0.f, 0.66f, 1.f);
	const FLinearColor ValueColor(1.f, 0.030249f, 0.100024f);
}

AISLController::AISLController()
{
	PixelStreamingInput = CreateDefaultSubobject<UPixelStreamingInput>(TEXT("PixelStreamingInput"));

	MontageFolder.Path = TEXT("/Game/Montages");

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
}

bool AISLController::PlaySign(const FString& SignName, float PlayRate, bool bStopAllMontages)
{
	const TObjectPtr<UAnimMontage>* Montage = MontageMap.Find(SignName);
	if (Montage && *Montage)
	{
		PlayMontageOnAvatar(*Montage, PlayRate, bStopAllMontages);
		return true;
	}

	PrintDebug(FString::Printf(TEXT("Montage Not Valid: %s"), *SignName), MessageColor, 2.f);
	PlayMontageOnAvatar(DefaultMontage, 1.f, bStopAllMontages);
	return false;
}

float AISLController::PlayMontageOnAvatar(UAnimMontage* Montage, float PlayRate, bool bStopAllMontages)
{
	if (!Montage)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: no montage to play."), *GetName());
		return 0.f;
	}

	USkeletalMeshComponent* Mesh = GetAvatarMesh();
	UAnimInstance* AnimInstance = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (!AnimInstance)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: cannot play %s, the avatar has no animated skeletal mesh."), *GetName(), *Montage->GetName());
		return 0.f;
	}

	return AnimInstance->Montage_Play(Montage, PlayRate, EMontagePlayReturnType::MontageLength, 0.f, bStopAllMontages);
}

AActor* AISLController::SwitchAvatar(FName AvatarName)
{
	const TSubclassOf<AActor>* AvatarClass = AvatarClasses.Find(AvatarName);
	if (!AvatarClass || !*AvatarClass)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: no avatar class registered as '%s'."), *GetName(), *AvatarName.ToString());
		return nullptr;
	}

	// With no avatar to replace, spawn where this controller stands.
	const FTransform SpawnTransform = Avatar ? Avatar->GetActorTransform() : GetActorTransform();

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* NewAvatar = GetWorld()->SpawnActor<AActor>(*AvatarClass, SpawnTransform, SpawnParams);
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
	PrintDebug(TEXT("Input From Pixel Streaming: ") + Descriptor, MessageColor, 10.f);

	// The descriptor arrives with its quotes escaped; drop the backslashes so it parses as JSON.
	const FString Json = Descriptor.Replace(TEXT("\\"), TEXT(""));
	PrintDebug(Json, MessageColor, 10.f);

	FString Animation;
	double Speed = 0.0;
	TSharedPtr<FJsonObject> Message;
	if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Message) && Message.IsValid())
	{
		Message->TryGetStringField(TEXT("animation"), Animation);
		Message->TryGetNumberField(TEXT("speed"), Speed);
	}
	else
	{
		UE_LOG(LogISL, Warning, TEXT("%s: Pixel Streaming message is not a JSON object: %s"), *GetName(), *Json);
	}

	// A missing or non-positive speed would freeze the montage, so play those at normal speed.
	if (Speed <= 0.0)
	{
		Speed = 1.0;
	}

	PrintDebug(Animation, ValueColor, 10.f);
	PrintDebug(FString::SanitizeFloat(Speed), ValueColor, 10.f);

	PlaySign(Animation, static_cast<float>(Speed));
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

void AISLController::HandleSignKey(FKey Key)
{
	if (const FString* SignName = SignKeys.Find(Key))
	{
		PlaySign(*SignName, 1.f, true);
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
	PlaySign(SignName, 1.f, true);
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
