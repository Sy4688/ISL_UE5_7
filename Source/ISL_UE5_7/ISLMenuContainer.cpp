// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLMenuContainer.h"

#include "ISLControlMenuWidget.h"
#include "Components/InputComponent.h"
#include "Components/WidgetComponent.h"
#include "Components/WidgetInteractionComponent.h"
#include "Kismet/GameplayStatics.h"

UISLControlMenuWidget* AISLMenuContainer::GetControlMenu()
{
	UWidgetComponent* WidgetComponent = GetMenuWidgetComponent();
	if (!WidgetComponent)
	{
		return nullptr;
	}

	// The component creates its widget on BeginPlay, which may not have run yet.
	WidgetComponent->InitWidget();
	return Cast<UISLControlMenuWidget>(WidgetComponent->GetUserWidgetObject());
}

UWidgetComponent* AISLMenuContainer::GetMenuWidgetComponent() const
{
	return FindComponentByClass<UWidgetComponent>();
}

UWidgetInteractionComponent* AISLMenuContainer::GetWidgetInteraction() const
{
	return FindComponentByClass<UWidgetInteractionComponent>();
}

void AISLMenuContainer::BeginPlay()
{
	Super::BeginPlay();

	if (!bForwardMouseClicks)
	{
		return;
	}

	EnableInput(UGameplayStatics::GetPlayerController(this, 0));
	if (InputComponent)
	{
		InputComponent->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &AISLMenuContainer::HandleMousePressed);
		InputComponent->BindKey(EKeys::LeftMouseButton, IE_Released, this, &AISLMenuContainer::HandleMouseReleased);
	}
}

void AISLMenuContainer::HandleMousePressed()
{
	if (UWidgetInteractionComponent* Interaction = GetWidgetInteraction())
	{
		Interaction->PressPointerKey(EKeys::LeftMouseButton);
	}
}

void AISLMenuContainer::HandleMouseReleased()
{
	if (UWidgetInteractionComponent* Interaction = GetWidgetInteraction())
	{
		Interaction->ReleasePointerKey(EKeys::LeftMouseButton);
	}
}
